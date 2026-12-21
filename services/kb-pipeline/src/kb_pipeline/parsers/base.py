from typing import Protocol

from kb_pipeline.models import ExtractedFact, FetchResult, SourceRecord


class Parser(Protocol):
    def extract(self, source: SourceRecord, fetched: FetchResult) -> list[ExtractedFact]:
        """Return citation-backed facts extracted from one fetched source page."""
