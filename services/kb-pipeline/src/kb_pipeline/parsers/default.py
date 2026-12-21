from kb_pipeline.extractor import Extractor
from kb_pipeline.models import ExtractedFact, FetchResult, SourceRecord


class DefaultParser:
    """Shared HTML parser used unless a school registers a custom extractor."""

    def __init__(self) -> None:
        self._extractor = Extractor()

    def extract(self, source: SourceRecord, fetched: FetchResult) -> list[ExtractedFact]:
        return self._extractor.extract(source, fetched)
