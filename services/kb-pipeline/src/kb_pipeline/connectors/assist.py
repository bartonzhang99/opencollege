from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

from kb_pipeline.connectors.base import Claim, DiscoveredItem, ExtractedRecord, FetchedPayload
from kb_pipeline.paths import resolve_data_root


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class AssistOrgConnector:
    connector_id = "assist_org"
    source_tier = "assist_org"

    def __init__(self, *, data_root: Path | None = None, fixture_dir: Path | None = None) -> None:
        self._root = data_root or resolve_data_root()
        self._fixture_dir = fixture_dir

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
        path = self._root / "overrides" / "community-colleges" / item.external_id / "transfer" / "articulation.yaml"
        body = path.read_text(encoding="utf-8")
        return FetchedPayload(item=item, http_status=200, body=body, content_sha256=_sha256(body))

    def extract(self, fetched: FetchedPayload) -> ExtractedRecord:
        try:
            payload = json.loads(fetched.body)
        except json.JSONDecodeError:
            loaded = yaml.safe_load(fetched.body) or {}
            payload = loaded if isinstance(loaded, dict) else {}
        return ExtractedRecord(item=fetched.item, payload=payload if isinstance(payload, dict) else {})

    def emit_claims(self, extracted: ExtractedRecord) -> list[Claim]:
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
