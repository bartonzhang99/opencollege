from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine

from kb_pipeline.connectors.base import Claim, FetchedPayload
from kb_pipeline.db import normalize_pipeline_database_url


class SchemaMissingError(RuntimeError):
    """The Postgres database has not been set up by the API yet."""


# For the pipeline's own SQLite files only. On Postgres the tables belong to the API's Alembic
# migrations (apps/api/alembic).
SQLITE_SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS source_snapshots (
        id TEXT PRIMARY KEY,
        connector_id TEXT NOT NULL,
        external_id TEXT NOT NULL,
        source_url TEXT NOT NULL,
        content_sha256 TEXT NOT NULL,
        http_status INTEGER NOT NULL,
        parser_version TEXT NOT NULL,
        fetched_at TIMESTAMP WITH TIME ZONE NOT NULL,
        raw_payload TEXT NOT NULL,
        UNIQUE (connector_id, external_id, content_sha256)
    )
    """,
    """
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
        observed_at TIMESTAMP WITH TIME ZONE NOT NULL,
        verified_by TEXT,
        verified_at TEXT,
        quarantined BOOLEAN NOT NULL,
        quarantine_reason TEXT,
        UNIQUE (snapshot_id, institution_slug, domain, field_key)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS data_releases (
        release_id TEXT PRIMARY KEY,
        version_tag TEXT NOT NULL UNIQUE,
        status TEXT NOT NULL,
        institution_count INTEGER NOT NULL,
        claim_count INTEGER NOT NULL,
        quarantined_count INTEGER NOT NULL,
        quality_report_json TEXT NOT NULL,
        content_hash TEXT,
        published_at TIMESTAMP WITH TIME ZONE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS canonical_institutions (
        id TEXT PRIMARY KEY,
        release_id TEXT NOT NULL,
        slug TEXT NOT NULL,
        ipeds_unitid INTEGER,
        payload_json TEXT NOT NULL,
        CONSTRAINT uq_canonical_institutions_release_slug UNIQUE (release_id, slug)
    )
    """,
]


class PlatformStore:
    def __init__(self, path: Path | None = None, database_url: str | None = None) -> None:
        if path is not None:
            url = f"sqlite:///{path}"
        else:
            url = normalize_pipeline_database_url(database_url or os.environ.get("DATABASE_URL"))
        self._url = url
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        self._engine: Engine = create_engine(url, future=True, pool_pre_ping=True, connect_args=connect_args)
        if self._engine.dialect.name == "sqlite":
            with self._engine.begin() as connection:
                for statement in SQLITE_SCHEMA_STATEMENTS:
                    connection.execute(text(statement))
        elif not inspect(self._engine).has_table("data_releases"):
            raise SchemaMissingError(
                "This database has no OpenCollege tables yet. Start the API once, or run "
                "`alembic upgrade head` in apps/api, then run the pipeline again."
            )

    def close(self) -> None:
        self._engine.dispose()

    def upsert_snapshot(self, fetched: FetchedPayload, parser_version: str = "connector-1") -> str:
        with self._engine.begin() as connection:
            existing = connection.execute(
                text(
                    """
                    SELECT id FROM source_snapshots
                    WHERE connector_id = :connector_id AND external_id = :external_id AND content_sha256 = :digest
                    """
                ),
                {
                    "connector_id": fetched.item.connector_id,
                    "external_id": fetched.item.external_id,
                    "digest": fetched.content_sha256,
                },
            ).fetchone()
            if existing:
                return str(existing[0])
            snapshot_id = str(uuid4())
            connection.execute(
                text(
                    """
                    INSERT INTO source_snapshots (
                        id, connector_id, external_id, source_url, content_sha256,
                        http_status, parser_version, fetched_at, raw_payload
                    ) VALUES (
                        :id, :connector_id, :external_id, :source_url, :digest,
                        :http_status, :parser_version, :fetched_at, :raw_payload
                    )
                    """
                ),
                {
                    "id": snapshot_id,
                    "connector_id": fetched.item.connector_id,
                    "external_id": fetched.item.external_id,
                    "source_url": fetched.item.source_url,
                    "digest": fetched.content_sha256,
                    "http_status": fetched.http_status,
                    "parser_version": parser_version,
                    "fetched_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
                    "raw_payload": json.dumps({"body": fetched.body}, ensure_ascii=False),
                },
            )
            return snapshot_id

    def insert_claim(self, snapshot_id: str, claim: Claim) -> None:
        with self._engine.begin() as connection:
            existing = connection.execute(
                text(
                    """
                    SELECT id FROM institution_claims
                    WHERE snapshot_id = :snapshot_id AND institution_slug = :slug
                      AND domain = :domain AND field_key = :field_key
                    """
                ),
                {
                    "snapshot_id": snapshot_id,
                    "slug": claim.institution_slug,
                    "domain": claim.domain,
                    "field_key": claim.field_key,
                },
            ).fetchone()
            if existing:
                return
            connection.execute(
                text(
                    """
                    INSERT INTO institution_claims (
                        id, snapshot_id, institution_slug, ipeds_unitid, cycle_year, domain, field_key,
                        value_json, source_tier, source_url, confidence, observed_at, verified_by,
                        quarantined, quarantine_reason
                    ) VALUES (
                        :id, :snapshot_id, :slug, :ipeds, :cycle_year, :domain, :field_key,
                        :value_json, :source_tier, :source_url, :confidence, :observed_at, :verified_by,
                        :quarantined, :quarantine_reason
                    )
                    """
                ),
                {
                    "id": str(uuid4()),
                    "snapshot_id": snapshot_id,
                    "slug": claim.institution_slug,
                    "ipeds": claim.ipeds_unitid,
                    "cycle_year": claim.cycle_year,
                    "domain": claim.domain,
                    "field_key": claim.field_key,
                    "value_json": json.dumps(claim.value, ensure_ascii=False),
                    "source_tier": claim.source_tier,
                    "source_url": claim.source_url,
                    "confidence": claim.confidence,
                    "observed_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
                    "verified_by": claim.source_tier,
                    "quarantined": claim.quarantined,
                    "quarantine_reason": claim.quarantine_reason,
                },
            )

    def count_claims(self) -> int:
        with self._engine.begin() as connection:
            row = connection.execute(text("SELECT COUNT(*) FROM institution_claims")).fetchone()
            return int(row[0] if row else 0)

    def list_claims(
        self,
        *,
        institution_slug: str | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> list[Claim]:
        sql = "SELECT * FROM institution_claims"
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if institution_slug:
            sql += " WHERE institution_slug = :slug"
            params["slug"] = institution_slug
        sql += " ORDER BY institution_slug, domain, field_key LIMIT :limit OFFSET :offset"
        with self._engine.begin() as connection:
            rows = connection.execute(text(sql), params).mappings().all()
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

    def list_all_claims(self) -> list[Claim]:
        claims: list[Claim] = []
        offset = 0
        while True:
            batch = self.list_claims(limit=500, offset=offset)
            claims.extend(batch)
            if len(batch) < 500:
                return claims
            offset += 500

    def latest_release(self) -> dict[str, Any] | None:
        with self._engine.begin() as connection:
            row = connection.execute(
                text("SELECT * FROM data_releases WHERE status = 'published' ORDER BY published_at DESC")
            ).mappings().first()
        return dict(row) if row else None

    def latest_resolved(self) -> dict[str, dict[str, Any]]:
        release = self.latest_release()
        if release is None:
            return {}
        with self._engine.begin() as connection:
            rows = connection.execute(
                text("SELECT slug, payload_json FROM canonical_institutions WHERE release_id = :release_id"),
                {"release_id": release["release_id"]},
            ).mappings().all()
        resolved: dict[str, dict[str, Any]] = {}
        for row in rows:
            payload = json.loads(row["payload_json"])
            resolved[row["slug"]] = payload if isinstance(payload, dict) else {}
        return resolved

    def publish_release(
        self,
        *,
        version_tag: str,
        resolved: dict[str, dict[str, Any]],
        claim_count: int,
        quarantined_count: int,
        quality_report: dict[str, Any],
        status: str = "published",
    ) -> str:
        release_id = str(uuid4())
        now = datetime.now(UTC).replace(microsecond=0).isoformat()
        with self._engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO data_releases (
                        release_id, version_tag, status, institution_count, claim_count,
                        quarantined_count, quality_report_json, published_at
                    ) VALUES (
                        :release_id, :version_tag, :status, :institution_count, :claim_count,
                        :quarantined_count, :quality_report_json, :published_at
                    )
                    """
                ),
                {
                    "release_id": release_id,
                    "version_tag": version_tag,
                    "status": status,
                    "institution_count": len(resolved),
                    "claim_count": claim_count,
                    "quarantined_count": quarantined_count,
                    "quality_report_json": json.dumps(quality_report),
                    "published_at": now if status == "published" else None,
                },
            )
            if status == "published":
                for slug, payload in resolved.items():
                    connection.execute(
                        text(
                            """
                            INSERT INTO canonical_institutions (id, release_id, slug, ipeds_unitid, payload_json)
                            VALUES (:id, :release_id, :slug, :ipeds, :payload)
                            """
                        ),
                        {
                            "id": str(uuid4()),
                            "release_id": release_id,
                            "slug": slug,
                            "ipeds": payload.get("profile.ipeds_unitid"),
                            "payload": json.dumps(payload, ensure_ascii=False),
                        },
                    )
        return release_id

    def export_sqlite(self, output: Path) -> None:
        if not self._url.startswith("sqlite:///"):
            raise RuntimeError("sqlite export requires a SQLite DATABASE_URL")
        source = Path(self._url.removeprefix("sqlite:///"))
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(source.read_bytes())
