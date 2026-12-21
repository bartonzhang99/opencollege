from pathlib import Path

from kb_pipeline.fetcher import Fetcher
from kb_pipeline.hasher import diff_status
from kb_pipeline.models import DiffResult, PipelineReport, VerifiedFact
from kb_pipeline.parsers.registry import parser_for
from kb_pipeline.registry import SOURCES
from kb_pipeline.store import KnowledgeStore
from kb_pipeline.verifier import Verifier


def run_pipeline(
    *,
    store_path: Path,
    fixture_dir: Path | None = None,
    source_ids: list[str] | None = None,
    store_root: Path | None = None,
    dry_run: bool = False,
) -> PipelineReport:
    store = None if dry_run else KnowledgeStore(store_path, root=store_root)
    fetcher = Fetcher(fixture_dir=fixture_dir)
    verifier = Verifier()
    selected = [source for source in SOURCES if source_ids is None or source.id in source_ids]

    fetched_count = 0
    changed_count = 0
    verified: list[VerifiedFact] = []

    for source in selected:
        fetched = fetcher.fetch(source)
        fetched_count += 1
        previous = None if store is None else store.previous_hash(source.id)
        status = diff_status(
            previous,
            fetched.content_hash or None,
            fetched.status_code >= 400 or not fetched.body,
        )
        diff = DiffResult(
            source_id=source.id,
            status=status,  # type: ignore[arg-type]
            previous_hash=previous,
            content_hash=fetched.content_hash or None,
        )
        if diff.status in {"unchanged", "error"}:
            continue
        changed_count += 1
        source_facts: list[VerifiedFact] = []
        parser = parser_for(source.id)
        for fact in parser.extract(source, fetched):
            checked = verifier.verify(fact)
            source_facts.append(checked)
            if store is not None and checked.publish_state != "rejected":
                store.upsert(checked)
        # Persist the hash only after facts are written so a failed write retries.
        if store is not None:
            store.remember_hash(source.id, fetched.content_hash)
        verified.extend(source_facts)

    return PipelineReport(
        fetched=fetched_count,
        changed=changed_count,
        published=sum(1 for item in verified if item.publish_state == "published"),
        review=sum(1 for item in verified if item.publish_state == "review"),
        rejected=sum(1 for item in verified if item.publish_state == "rejected"),
        facts=verified,
    )
