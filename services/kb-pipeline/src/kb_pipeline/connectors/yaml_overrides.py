from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import yaml

from kb_pipeline.connectors.base import Claim, DiscoveredItem, ExtractedRecord, FetchedPayload
from kb_pipeline.paths import resolve_data_root


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class YamlOverridesConnector:
    connector_id = "yaml_overrides"
    source_tier = "human_override"

    def __init__(self, data_root: Path | None = None) -> None:
        self._root = data_root or resolve_data_root()

    def discover(self, school: str | None = None) -> list[DiscoveredItem]:
        items: list[DiscoveredItem] = []
        overrides = self._root / "overrides"
        for folder in ("universities", "community-colleges"):
            base = overrides / folder
            if not base.is_dir():
                continue
            for directory in sorted(path for path in base.iterdir() if path.is_dir()):
                if school and directory.name != school:
                    continue
                for path in sorted(directory.rglob("*")):
                    if path.is_file():
                        relative = str(path.relative_to(self._root))
                        items.append(
                            DiscoveredItem(
                                connector_id=self.connector_id,
                                external_id=relative,
                                source_url=f"file://{relative}",
                                institution_slug=directory.name,
                            )
                        )
        return items

    def fetch(self, item: DiscoveredItem) -> FetchedPayload:
        path = self._root / item.external_id
        body = path.read_text(encoding="utf-8")
        return FetchedPayload(item=item, http_status=200, body=body, content_sha256=_sha256(body))

    def extract(self, fetched: FetchedPayload) -> ExtractedRecord:
        path = Path(fetched.item.external_id)
        payload: dict[str, Any]
        if path.suffix in {".yaml", ".yml"}:
            loaded = yaml.safe_load(fetched.body) or {}
            payload = loaded if isinstance(loaded, dict) else {"value": loaded}
        else:
            payload = {"text": fetched.body}
        payload["_path"] = fetched.item.external_id
        payload["_slug"] = fetched.item.institution_slug
        return ExtractedRecord(item=fetched.item, payload=payload)

    def emit_claims(self, extracted: ExtractedRecord) -> list[Claim]:
        slug = str(extracted.payload.get("_slug") or extracted.item.institution_slug or "")
        path = str(extracted.payload.get("_path") or "")
        ipeds = extracted.payload.get("ipeds_unitid")
        source_url = extracted.item.source_url
        claims: list[Claim] = []

        def add(domain: str, field_key: str, value: Any, cycle_year: str | None = None) -> None:
            claims.append(
                Claim(
                    institution_slug=slug,
                    ipeds_unitid=int(ipeds) if isinstance(ipeds, int) else None,
                    cycle_year=cycle_year,
                    domain=domain,
                    field_key=field_key,
                    value=value,
                    source_tier=self.source_tier,
                    source_url=source_url,
                    confidence=1.0,
                )
            )

        if path.endswith("profile.yaml"):
            add("profile", "name", extracted.payload.get("name"))
            add("profile", "ipeds_unitid", extracted.payload.get("ipeds_unitid"))
            add("profile", "city", extracted.payload.get("city"))
            add("profile", "state", extracted.payload.get("state"))
        elif "/admissions/" in path.replace("\\", "/"):
            add("admissions", "deadlines", extracted.payload.get("deadlines"), extracted.payload.get("cycle_year"))
            add("admissions", "acceptance_rate", extracted.payload.get("acceptance_rate"), extracted.payload.get("cycle_year"))
            add("admissions", "tuition_usd", extracted.payload.get("tuition_usd"), extracted.payload.get("cycle_year"))
        elif path.endswith("articulation.yaml"):
            add("transfer", "tag_participates", extracted.payload.get("tag_participates"))
            add("transfer", "articulation", extracted.payload.get("articulation") or {})
        return claims
