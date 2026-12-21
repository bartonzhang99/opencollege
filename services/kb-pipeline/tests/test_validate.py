from pathlib import Path

import pytest

from kb_pipeline.cli import main
from kb_pipeline.registry import source_by_id
from kb_pipeline.sources.manifests import discover_sources, source_ids_for_school
from kb_pipeline.validators.catalog import validate_data_dir


def test_validate_accepts_repo_manifests() -> None:
    report = validate_data_dir()
    assert report.ok, report.render()
    assert any("universities/" in item for item in report.passed)


def test_discover_sources_includes_legacy_pipeline_ids() -> None:
    ids = {source.id for source in discover_sources()}
    assert {"stanford", "berkeley", "tag", "assist", "mit"} <= ids
    stanford = source_by_id("stanford")
    assert stanford.url == "https://admission.stanford.edu/apply/"
    assert source_ids_for_school("uc-berkeley") == ["berkeley", "cds-berkeley"]
    assert source_ids_for_school("stanford") == ["stanford"]


def test_validate_cli_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    try:
        main(["validate"])
    except SystemExit as error:
        assert error.code == 0
    captured = capsys.readouterr()
    assert "PASS" in captured.out


def test_sync_dry_run_does_not_write_store(tmp_path: Path) -> None:
    store = tmp_path / "store.json"
    fixtures = Path(__file__).resolve().parents[1] / "fixtures"
    try:
        main(
            [
                "sync",
                "--school",
                "stanford",
                "--dry-run",
                "--store",
                str(store),
                "--fixtures",
                str(fixtures),
            ]
        )
    except SystemExit as error:
        assert error.code == 0
    assert not store.exists()
