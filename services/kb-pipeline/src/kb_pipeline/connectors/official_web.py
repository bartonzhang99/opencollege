from __future__ import annotations

import hashlib

from kb_pipeline.connectors.base import Claim, DiscoveredItem, ExtractedRecord, FetchedPayload
from kb_pipeline.fetcher import Fetcher
from kb_pipeline.models import SourceRecord
from kb_pipeline.registry import SOURCES
from kb_pipeline.sources.manifests import source_ids_for_school


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class OfficialWebConnector:
    connector_id = "official_web"
    source_tier = "web_scraper"

    def __init__(self, fetcher: Fetcher | None = None) -> None:
        self._fetcher = fetcher or Fetcher()

    def discover(self, school: str | None = None) -> list[DiscoveredItem]:
        sources = SOURCES
        if school:
            try:
                allowed = set(source_ids_for_school(school))
            except KeyError:
                allowed = {school}
            sources = [source for source in SOURCES if source.id in allowed]
        return [
            DiscoveredItem(
                connector_id=self.connector_id,
                external_id=source.id,
                source_url=source.url,
                institution_slug=school,
            )
            for source in sources
        ]

    def fetch(self, item: DiscoveredItem) -> FetchedPayload:
        source = SourceRecord(
            id=item.external_id,
            name=item.external_id,
            url=item.source_url,
            cycle_year="Fall 2028",
            kind="admissions",
        )
        fetched = self._fetcher.fetch(source)
        body = fetched.body
        return FetchedPayload(
            item=item,
            http_status=fetched.status_code,
            body=body,
            content_sha256=fetched.content_hash or _sha256(body),
        )

    def extract(self, fetched: FetchedPayload) -> ExtractedRecord:
        return ExtractedRecord(
            item=fetched.item,
            payload={"text": fetched.body[:500], "url": fetched.item.source_url},
        )

    def emit_claims(self, extracted: ExtractedRecord) -> list[Claim]:
        slug = extracted.item.institution_slug or extracted.item.external_id
        return [
            Claim(
                institution_slug=slug,
                ipeds_unitid=None,
                cycle_year="Fall 2028",
                domain="web",
                field_key="page_summary",
                value=extracted.payload.get("text"),
                source_tier=self.source_tier,
                source_url=extracted.item.source_url,
                confidence=0.6,
            )
        ]
