import json
from pathlib import Path

import httpx
import pytest

from kb_pipeline.fetcher import Fetcher
from kb_pipeline.models import SourceRecord
from kb_pipeline.pipeline import run_pipeline
from kb_pipeline.safety import PathTraversalError, UnsafeUrlError, assert_safe_fetch_url, resolve_under_root
from kb_pipeline.store import KnowledgeStore

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _source(**overrides: str) -> SourceRecord:
    payload = {
        "id": "stanford",
        "name": "Stanford admission",
        "url": "https://admission.stanford.edu/apply/",
        "cycle_year": "Fall 2028",
        "kind": "admissions",
    }
    payload.update(overrides)
    return SourceRecord(**payload)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "ftp://example.com/admissions",
        "http://127.0.0.1/secret",
        "http://localhost/secret",
        "http://10.0.0.8/internal",
        "http://192.168.1.20/internal",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]/secret",
        "http://metadata.google.internal/",
    ],
)
def test_fetcher_blocks_ssrf_targets(url: str) -> None:
    with pytest.raises(UnsafeUrlError):
        assert_safe_fetch_url(url)
    result = Fetcher().fetch(_source(url=url))
    assert result.status_code == 599
    assert result.body == ""
    assert result.content_hash == ""


def test_fetcher_blocks_unsafe_redirects() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "admission.stanford.edu":
            return httpx.Response(302, headers={"location": "http://127.0.0.1/latest/meta-data"})
        return httpx.Response(200, text="should-not-fetch")

    client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False)
    result = Fetcher(client=client).fetch(_source())
    assert result.status_code == 599
    assert result.body == ""


def test_path_traversal_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(PathTraversalError):
        resolve_under_root(tmp_path, "../outside.json")
    with pytest.raises(PathTraversalError):
        resolve_under_root(tmp_path, tmp_path.parent / "outside.json")
    escaped = Fetcher(fixture_dir=FIXTURES).fetch(_source(id="../stanford"))
    assert escaped.status_code == 599
    assert escaped.body == ""
    with pytest.raises(PathTraversalError):
        KnowledgeStore(tmp_path / ".." / "escaped.json", root=tmp_path)


def test_failed_fetch_does_not_advance_hash(tmp_path: Path) -> None:
    store = tmp_path / "store.json"
    first = run_pipeline(store_path=store, fixture_dir=FIXTURES, source_ids=["stanford"])
    assert first.changed == 1
    remembered = KnowledgeStore(store).previous_hash("stanford")
    assert remembered

    empty_fixtures = tmp_path / "empty-fixtures"
    empty_fixtures.mkdir()
    failed = run_pipeline(store_path=store, fixture_dir=empty_fixtures, source_ids=["stanford"])
    assert failed.changed == 0
    assert KnowledgeStore(store).previous_hash("stanford") == remembered

    retry = run_pipeline(store_path=store, fixture_dir=FIXTURES, source_ids=["stanford"])
    assert retry.changed == 0
    assert KnowledgeStore(store).previous_hash("stanford") == remembered


def test_failed_write_does_not_advance_hash(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    store_path = tmp_path / "store.json"
    original_upsert = KnowledgeStore.upsert

    def boom(self: KnowledgeStore, fact: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(KnowledgeStore, "upsert", boom)
    with pytest.raises(OSError):
        run_pipeline(store_path=store_path, fixture_dir=FIXTURES, source_ids=["stanford"])
    assert KnowledgeStore(store_path).previous_hash("stanford") is None

    monkeypatch.setattr(KnowledgeStore, "upsert", original_upsert)
    retry = run_pipeline(store_path=store_path, fixture_dir=FIXTURES, source_ids=["stanford"])
    assert retry.changed == 1
    assert KnowledgeStore(store_path).previous_hash("stanford")


def test_atomic_write_keeps_original_file_on_replace_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = KnowledgeStore(tmp_path / "store.json")
    store.remember_hash("stanford", "abc123")
    original = (tmp_path / "store.json").read_text(encoding="utf-8")

    def fail_replace(src: str, dst: str) -> None:
        raise OSError("replace failed")

    monkeypatch.setattr("kb_pipeline.store.os.replace", fail_replace)
    with pytest.raises(OSError):
        store.remember_hash("stanford", "changed")

    assert (tmp_path / "store.json").read_text(encoding="utf-8") == original
    leftovers = list(tmp_path.glob(".store.json.*.tmp"))
    assert leftovers == []
    assert json.loads(original)["hashes"]["stanford"] == "abc123"


def test_fetcher_never_downloads_from_assist() -> None:
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, text="page")))
    result = Fetcher(client=client).fetch(_source(url="https://assist.org/"))
    assert result.status_code == 599
    assert result.body == ""
