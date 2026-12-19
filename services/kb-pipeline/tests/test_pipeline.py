from pathlib import Path

from kb_pipeline.extractor import Extractor
from kb_pipeline.fetcher import Fetcher
from kb_pipeline.hasher import content_hash, diff_status
from kb_pipeline.models import ExtractedFact
from kb_pipeline.pipeline import run_pipeline
from kb_pipeline.registry import source_by_id
from kb_pipeline.verifier import Verifier

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_hash_ignores_whitespace() -> None:
    assert content_hash("November  1") == content_hash("November 1")


def test_diff_detector_skips_unchanged_pages() -> None:
    digest = content_hash("same page")
    assert diff_status(digest, digest, False) == "unchanged"
    assert diff_status(None, digest, False) == "new"
    assert diff_status(digest, content_hash("new page"), False) == "changed"
    assert diff_status(digest, None, True) == "error"


def test_extractor_requires_source_cycle_and_snippet() -> None:
    source = source_by_id("stanford")
    fetched = Fetcher(fixture_dir=FIXTURES).fetch(source)
    facts = Extractor().extract(source, fetched)
    assert facts
    deadline = next(item for item in facts if item.field == "deadline")
    assert deadline.source_url == source.url
    assert deadline.cycle_year == "Fall 2028"
    assert "November 1" in deadline.snippet or deadline.value == "November 1"


def test_verifier_sends_low_confidence_to_review() -> None:
    fact = ExtractedFact(
        source_id="stanford",
        source_url="https://admission.stanford.edu/apply/",
        cycle_year="Fall 2028",
        field="page_summary",
        value="summary",
        snippet="Official source page captured.",
        confidence=0.55,
    )
    result = Verifier().verify(fact)
    assert result.publish_state == "review"


def test_verifier_rejects_non_https_source() -> None:
    fact = ExtractedFact(
        source_id="stanford",
        source_url="http://example.com",
        cycle_year="Fall 2028",
        field="deadline",
        value="November 1",
        snippet="Restrictive Early Action deadline is November 1.",
        confidence=0.9,
    )
    result = Verifier().verify(fact)
    assert result.publish_state == "rejected"


def test_pipeline_extracts_only_changed_pages(tmp_path: Path) -> None:
    store = tmp_path / "store.json"
    first = run_pipeline(store_path=store, fixture_dir=FIXTURES, source_ids=["stanford", "berkeley"])
    assert first.changed == 2
    assert first.published >= 1
    second = run_pipeline(store_path=store, fixture_dir=FIXTURES, source_ids=["stanford", "berkeley"])
    assert second.changed == 0
    assert second.published == 0
