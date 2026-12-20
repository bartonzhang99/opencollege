from __future__ import annotations

import json
import os
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from kb_pipeline.connectors.base import Claim, FetchedPayload

SCHEMA = """
CREATE TABLE IF NOT EXISTS source_snapshots (
    id TEXT PRIMARY KEY,
    connector_id TEXT NOT NULL,
    external_id TEXT NOT NULL,
    source_url TEXT NOT NULL,
    content_sha256 TEXT NOT NULL,
    http_status INTEGER NOT NULL,
    parser_version TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    raw_payload TEXT NOT NULL,
    UNIQUE (connector_id, external_id, content_sha256)
);
CREATE TABLE IF NOT EXISTS institution_claims (
    id TEXT PRIMARY KEY,
    snapshot_id TEXT NOT NULL,
    institution_slug TEXT NOT NULL,
    ipeds_unitid INTEGER,
    cycle_year TEXT,
    domain TEXT NOT NULL,
    field_key TEXT NOT NULL,
    value_json TEXT NOT NULL,
    source_tier TEXT NOT NULL,
    source_url TEXT NOT NULL,
    confidence REAL NOT NULL,
    observed_at TEXT NOT NULL,
    verified_by TEXT,
    quarantined INTEGER NOT NULL,
    quarantine_reason TEXT
);
CREATE TABLE IF NOT EXISTS data_releases (
    release_id TEXT PRIMARY KEY,
    version_tag TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL,
    institution_count INTEGER NOT NULL,
    claim_count INTEGER NOT NULL,
    quarantined_count INTEGER NOT NULL,
    quality_report_json TEXT NOT NULL,
    published_at TEXT
);
CREATE TABLE IF NOT EXISTS canonical_institutions (
    id TEXT PRIMARY KEY,
    release_id TEXT NOT NULL,
    slug TEXT NOT NULL,
    ipeds_unitid INTEGER,
    payload_json TEXT NOT NULL
);
"""


def default_database_path() -> Path:
    url = (os.environ.get("DATABASE_URL") or "").strip()
    if url.startswith("sqlite:///"):
        return Path(url.removeprefix("sqlite:///"))
    return Path("data/platform.db")


class PlatformStore:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path or default_database_path()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def upsert_snapshot(self, fetched: FetchedPayload, parser_version: str = "connector-1") -> str:
        existing = self._conn.execute(
            """
            SELECT id FROM source_snapshots
            WHERE connector_id = ? AND external_id = ? AND content_sha256 = ?
            """,
            (fetched.item.connector_id, fetched.item.external_id, fetched.content_sha256),
        ).fetchone()
        if existing:
            return str(existing["id"])
        snapshot_id = str(uuid4())
        self._conn.execute(
            """
            INSERT INTO source_snapshots (
                id, connector_id, external_id, source_url, content_sha256,
                http_status, parser_version, fetched_at, raw_payload
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                snapshot_id,
                fetched.item.connector_id,
                fetched.item.external_id,
                fetched.item.source_url,
                fetched.content_sha256,
                fetched.http_status,
                parser_version,
                datetime.now(UTC).replace(microsecond=0).isoformat(),
                json.dumps({"body": fetched.body}, ensure_ascii=False),
            ),
        )
        self._conn.commit()
        return snapshot_id

    def insert_claim(self, snapshot_id: str, claim: Claim) -> None:
        self._conn.execute(
            """
            INSERT INTO institution_claims (
                id, snapshot_id, institution_slug, ipeds_unitid, cycle_year, domain, field_key,
                value_json, source_tier, source_url, confidence, observed_at, verified_by,
                quarantined, quarantine_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid4()),
                snapshot_id,
                claim.institution_slug,
                claim.ipeds_unitid,
                claim.cycle_year,
                claim.domain,
                claim.field_key,
                json.dumps(claim.value, ensure_ascii=False),
                claim.source_tier,
                claim.source_url,
                claim.confidence,
                datetime.now(UTC).replace(microsecond=0).isoformat(),
                claim.source_tier,
                1 if claim.quarantined else 0,
                claim.quarantine_reason,
            ),
        )
        self._conn.commit()

    def list_claims(self) -> list[Claim]:
        rows = self._conn.execute("SELECT * FROM institution_claims").fetchall()
        claims: list[Claim] = []
        for row in rows:
            claims.append(
                Claim(
                    institution_slug=row["institution_slug"],
                    ipeds_unitid=row["ipeds_unitid"],
                    cycle_year=row["cycle_year"],
                    domain=row["domain"],
                    field_key=row["field_key"],
                    value=json.loads(row["value_json"]),
                    source_tier=row["source_tier"],
                    source_url=row["source_url"],
                    confidence=row["confidence"],
                    quarantined=bool(row["quarantined"]),
                    quarantine_reason=row["quarantine_reason"],
                )
            )
        return claims

    def latest_release(self) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM data_releases WHERE status = 'published' ORDER BY published_at DESC"
        ).fetchone()
        return dict(row) if row else None

    def publish_release(
        self,
        *,
        version_tag: str,
        resolved: dict[str, dict[str, Any]],
        claim_count: int,
        quarantined_count: int,
        quality_report: dict[str, Any],
    ) -> str:
        release_id = str(uuid4())
        now = datetime.now(UTC).replace(microsecond=0).isoformat()
        self._conn.execute(
            """
            INSERT INTO data_releases (
                release_id, version_tag, status, institution_count, claim_count,
                quarantined_count, quality_report_json, published_at
            ) VALUES (?, ?, 'published', ?, ?, ?, ?, ?)
            """,
            (
                release_id,
                version_tag,
                len(resolved),
                claim_count,
                quarantined_count,
                json.dumps(quality_report),
                now,
            ),
        )
        for slug, payload in resolved.items():
            self._conn.execute(
                """
                INSERT INTO canonical_institutions (id, release_id, slug, ipeds_unitid, payload_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    str(uuid4()),
                    release_id,
                    slug,
                    payload.get("profile.ipeds_unitid"),
                    json.dumps(payload, ensure_ascii=False),
                ),
            )
        self._conn.commit()
        return release_id

    def export_sqlite(self, output: Path) -> None:
        output.parent.mkdir(parents=True, exist_ok=True)
        dest = sqlite3.connect(output)
        self._conn.backup(dest)
        dest.close()
