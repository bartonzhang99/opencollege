from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from kb_pipeline.connectors.base import Claim, DiscoveredItem, ExtractedRecord, FetchedPayload
from kb_pipeline.paths import resolve_data_root
from kb_pipeline.safety import assert_safe_fetch_url

import httpx


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class AssistOrgConnector:
    """Fetch live or fixture ASSIST snapshots. Local YAML is not labeled assist_org."""

    connector_id = "assist_org"
    source_tier = "assist_org"

    def __init__(
        self,
        *,
        data_root: Path | None = None,
        fixture_dir: Path | None = None,
        client: httpx.Client | None = None,
        allow_live: bool = False,
    ) -> None:
        self._root = data_root or resolve_data_root()
        self._fixture_dir = fixture_dir
        self._client = client
        self._allow_live = allow_live

    def discover(self, school: str | None = None) -> list[DiscoveredItem]:
        items: list[DiscoveredItem] = []
        colleges = self._root / "overrides" / "community-colleges"
        for directory in sorted(path for path in colleges.iterdir() if path.is_dir()):
            if school and directory.name != school:
                continue
            items.append(
                DiscoveredItem(
                    connector_id=self.connector_id,
                    external_id=directory.name,
                    source_url="https://assist.org/",
                    institution_slug=directory.name,
                )
            )
        return items

    def fetch(self, item: DiscoveredItem) -> FetchedPayload:
        if self._fixture_dir is not None:
            fixture = self._fixture_dir / f"assist-{item.external_id}.json"
            if fixture.is_file():
                body = fixture.read_text(encoding="utf-8")
                return FetchedPayload(item=item, http_status=200, body=body, content_sha256=_sha256(body))
            return FetchedPayload(item=item, http_status=599, body="", content_sha256="")
        if not self._allow_live:
            return FetchedPayload(item=item, http_status=599, body="", content_sha256="")
        assert_safe_fetch_url(item.source_url)
        client = self._client or httpx.Client(timeout=20, follow_redirects=False)
        close = self._client is None
        try:
            response = client.get(item.source_url, follow_redirects=False)
            body = response.text
            return FetchedPayload(
                item=item,
                http_status=response.status_code,
                body=body,
                content_sha256=_sha256(body) if response.status_code < 400 else "",
            )
        except httpx.HTTPError:
            return FetchedPayload(item=item, http_status=599, body="", content_sha256="")
        finally:
            if close:
                client.close()

    def extract(self, fetched: FetchedPayload) -> ExtractedRecord:
        if not fetched.body:
            return ExtractedRecord(item=fetched.item, payload={})
        payload = json.loads(fetched.body)
        return ExtractedRecord(item=fetched.item, payload=payload if isinstance(payload, dict) else {})

    def emit_claims(self, extracted: ExtractedRecord) -> list[Claim]:
        if not extracted.payload:
            return []
        slug = extracted.item.institution_slug or extracted.item.external_id
        articulation = extracted.payload.get("articulation") or extracted.payload.get("agreements") or {}
        return [
            Claim(
                institution_slug=slug,
                ipeds_unitid=None,
                cycle_year="Fall 2028",
                domain="transfer",
                field_key="articulation",
                value=articulation,
                source_tier=self.source_tier,
                source_url="https://assist.org/",
                confidence=0.92,
            )
        ]
