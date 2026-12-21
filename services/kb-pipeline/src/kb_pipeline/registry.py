from kb_pipeline.models import SourceRecord
from kb_pipeline.sources.manifests import discover_sources

SOURCES: list[SourceRecord] = discover_sources()


def source_by_id(source_id: str) -> SourceRecord:
    for source in SOURCES:
        if source.id == source_id:
            return source
    raise KeyError(source_id)
