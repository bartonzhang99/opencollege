from pathlib import Path

import pytest
from samples import AGREEMENT_URL

from kb_pipeline.cli import main
from kb_pipeline.registry import source_by_id
from kb_pipeline.sources.manifests import discover_sources, source_ids_for_school
from kb_pipeline.validators.catalog import ValidationReport, _validate_pathways, validate_data_dir
from kb_pipeline.validators.citations import agreement_citation_error, is_agreement_url

UNVERIFIED = {"sourceUrl": "https://assist.org/", "agreementStatus": "unverified"}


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


@pytest.mark.parametrize(
    "url",
    [
        "https://assist.org/",
        "https://assist.org/transfer/results?year=75&institution=58&agreement=79",
        AGREEMENT_URL.replace("institution=58", "institution=59"),
        AGREEMENT_URL.replace("https://assist.org", "https://assist.org.example.com"),
    ],
)
def test_other_urls_are_not_agreements(url: str) -> None:
    assert not is_agreement_url(url)


def test_agreement_urls_are_recognized() -> None:
    assert is_agreement_url(AGREEMENT_URL)
    assert is_agreement_url("https://www.assist.org/transfer/report/24146299")


@pytest.mark.parametrize(
    "pathway",
    [
        "text",
        {},
        {"id": "a", "requiredCourses": []},
        {"id": "a", "requiredCourses": [{"code": "MATH 1"}], "citation": UNVERIFIED},
        {"id": "a", "requiredCourses": [], "citation": {**UNVERIFIED, "agreementStatus": "linked"}},
    ],
)
def test_bad_pathways_are_reported(pathway: object) -> None:
    report = ValidationReport()
    _validate_pathways(report, [pathway])
    assert len(report.failed) == 1


def test_transfer_records_are_linked_or_flagged() -> None:
    home = "https://assist.org/"
    assert agreement_citation_error({"sourceUrl": home, "agreementStatus": "unverified"}, []) is None
    assert agreement_citation_error({"sourceUrl": AGREEMENT_URL, "agreementStatus": "linked"}, ["ucla"]) is None
    assert agreement_citation_error({"sourceUrl": home}, []) is not None
    assert agreement_citation_error({"sourceUrl": home, "agreementStatus": "linked"}, ["ucla"]) is not None
    assert agreement_citation_error({"sourceUrl": AGREEMENT_URL, "agreementStatus": "unverified"}, []) is not None
    assert agreement_citation_error({"sourceUrl": AGREEMENT_URL, "agreementStatus": "linked"}, []) is not None
