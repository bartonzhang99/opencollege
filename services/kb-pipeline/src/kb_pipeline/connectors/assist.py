from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from kb_pipeline.connectors.base import Claim, DiscoveredItem, ExtractedRecord, FetchedPayload, SourceUnavailableError
from kb_pipeline.paths import resolve_data_root
from kb_pipeline.safety import ASSIST_ACCESS_NOTE
from kb_pipeline.validators.citations import ASSIST_HOME, is_agreement_url


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class AssistOrgConnector:
    """Read ASSIST agreement files from a folder. It never downloads anything from assist.org.

    ASSIST prohibits automated access to its data without permission, and its API needs a key
    issued under a license. Add the API client here once OpenCollege holds one.
    """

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
                    source_url=ASSIST_HOME,
                    institution_slug=directory.name,
                )
            )
        return items

    def fetch(self, item: DiscoveredItem) -> FetchedPayload:
        if self._fixture_dir is None:
            raise SourceUnavailableError(ASSIST_ACCESS_NOTE)
        fixture = self._fixture_dir / f"assist-{item.external_id}.json"
        if not fixture.is_file():
            return FetchedPayload(item=item, http_status=599, body="", content_sha256="")
        body = fixture.read_text(encoding="utf-8")
        return FetchedPayload(item=item, http_status=200, body=body, content_sha256=_sha256(body))

    def extract(self, fetched: FetchedPayload) -> ExtractedRecord:
        if not fetched.body:
            return ExtractedRecord(item=fetched.item, payload={})
        payload = json.loads(fetched.body)
        return ExtractedRecord(item=fetched.item, payload=payload if isinstance(payload, dict) else {})

    def emit_claims(self, extracted: ExtractedRecord) -> list[Claim]:
        slug = extracted.item.institution_slug or extracted.item.external_id
        return [self._claim(slug, agreement) for agreement in extracted.payload.get("agreements") or []]

    def _claim(self, slug: str, agreement: dict[str, Any]) -> Claim:
        """One claim per agreement, so that each one cites its own page."""
        url = str(agreement.get("url") or "")
        linked = is_agreement_url(url)
        return Claim(
            institution_slug=slug,
            ipeds_unitid=None,
            cycle_year=agreement.get("academic_year"),
            domain="transfer",
            field_key=f"agreement:{agreement['target']}:{agreement['major']}",
            value=agreement.get("courses") or [],
            source_tier=self.source_tier,
            source_url=url if linked else ASSIST_HOME,
            confidence=0.92,
            quarantined=not linked,
            quarantine_reason=None if linked else "no link to a specific ASSIST agreement",
        )
