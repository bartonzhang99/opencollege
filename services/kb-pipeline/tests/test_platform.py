from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

from kb_pipeline.cli import main
from kb_pipeline.connectors.assist import AssistOrgConnector
from kb_pipeline.connectors.base import Claim, ExtractedRecord
from kb_pipeline.connectors.registry import default_registry
from kb_pipeline.connectors.scorecard import CollegeScorecardConnector
from kb_pipeline.connectors.yaml_overrides import YamlOverridesConnector
from kb_pipeline.db import normalize_pipeline_database_url
from kb_pipeline.ingest import export_dataset, run_ingest, run_resolve
from kb_pipeline.platform_store import PlatformStore
from kb_pipeline.quality import QualityGateRunner
from kb_pipeline.resolver import ResolverEngine

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
# A real agreement page: Berkeley City College to UC Berkeley, Data Science, 2024-2025.
AGREEMENT_URL = (
    "https://assist.org/transfer/results?year=75&institution=58&agreement=79&agreementType=to"
    "&viewAgreementsOptions=true&view=agreement&viewBy=major&viewSendingAgreements=false"
    "&viewByKey=75%2F58%2Fto%2F79%2FMajor%2F648bdbf3-f87d-4a4e-7e0b-08dcb87d5deb"
)


def test_yaml_overrides_connector_emits_human_claims() -> None:
    connector = YamlOverridesConnector()
    items = connector.discover("stanford")
    assert items
    fetched = connector.fetch(next(item for item in items if item.external_id.endswith("profile.yaml")))
    claims = connector.emit_claims(connector.extract(fetched))
    assert any(claim.field_key == "ipeds_unitid" and claim.value == 243744 for claim in claims)
    assert all(claim.source_tier == "human_override" for claim in claims)


def test_scorecard_connector_reads_offline_fixture() -> None:
    connector = CollegeScorecardConnector(fixture_path=FIXTURES / "scorecard.json")
    item = connector.discover("uc-berkeley")[0]
    claims = connector.emit_claims(connector.extract(connector.fetch(item)))
    rate = next(claim for claim in claims if claim.field_key == "acceptance_rate")
    assert rate.value == 0.11
    assert rate.source_tier == "ipeds_scorecard"
    assert connector.discover("uc-davis")


def test_scorecard_rejects_unitid_mismatch() -> None:
    connector = CollegeScorecardConnector(fixture_path=FIXTURES / "scorecard.json")
    item = connector.discover("uc-berkeley")[0]
    mismatched = item.__class__(
        connector_id=item.connector_id,
        external_id="999999",
        source_url=item.source_url,
        institution_slug=item.institution_slug,
    )
    fetched = connector.fetch(mismatched)
    try:
        connector.extract(fetched)
        raise AssertionError("expected UNITID mismatch")
    except Exception as error:
        assert "UNITID mismatch" in str(error)


def test_assist_connector_reads_fixture() -> None:
    connector = AssistOrgConnector(fixture_dir=FIXTURES)
    item = connector.discover("de-anza")[0]
    claims = connector.emit_claims(connector.extract(connector.fetch(item)))
    assert claims[0].source_tier == "assist_org"
    assert claims[0].quarantined
    assert claims[0].quarantine_reason == "no link to a specific ASSIST agreement"


def test_assist_connector_cites_each_agreement() -> None:
    connector = AssistOrgConnector()
    item = connector.discover("de-anza")[0]
    agreement = {"target": "uc-berkeley", "major": "data-science", "courses": [], "url": AGREEMENT_URL}
    claim = connector.emit_claims(ExtractedRecord(item=item, payload={"agreements": [agreement]}))[0]
    assert claim.source_url == AGREEMENT_URL
    assert claim.field_key == "agreement:uc-berkeley:data-science"
    assert not claim.quarantined


def test_assist_import_says_why_it_was_skipped(capsys: pytest.CaptureFixture[str]) -> None:
    result = run_ingest(connector_name="assist_org", dry_run=True)
    assert result.claims == []
    assert "licensed key" in result.skipped["assist_org"]
    for command in ("ingest", "sync"):
        with pytest.raises(SystemExit) as stopped:
            main([command, "--connector", "assist_org", "--dry-run"])
        assert stopped.value.code == 1
    assert "licensed key" in capsys.readouterr().err


def test_resolver_prefers_human_override_over_scorecard() -> None:
    claims = [
        Claim("stanford", 243744, "Fall 2028", "admissions", "acceptance_rate", 0.04, "ipeds_scorecard", "https://collegescorecard.ed.gov/", 0.99),
        Claim("stanford", 243744, "Fall 2028", "admissions", "acceptance_rate", 0.05, "human_override", "file://overrides", 0.8),
    ]
    resolved = ResolverEngine().resolve(claims)
    assert resolved["stanford"]["admissions.acceptance_rate"] == 0.05


def test_quality_gate_quarantines_large_acceptance_rate_swing() -> None:
    claims = [
        Claim("stanford", 243744, "Fall 2028", "admissions", "acceptance_rate", 0.40, "ipeds_scorecard", "https://collegescorecard.ed.gov/", 0.9)
    ]
    previous = {"stanford": {"admissions.acceptance_rate": 0.04}}
    gated, report = QualityGateRunner().evaluate(claims, {"stanford": {}}, previous)
    assert gated[0].quarantined
    assert report.quarantined
    assert any("15 percentage points" in item for item in report.flagged)


def test_ingest_resolve_and_sqlite_export(tmp_path: Path) -> None:
    store = PlatformStore(tmp_path / "platform.db")
    registry = default_registry()
    result = run_ingest(connector_name="yaml_overrides", school="stanford", store=store, registry=registry)
    assert result.claims
    resolved, report = run_resolve(release_tag="test", store=store)
    assert "stanford" in resolved
    assert report.passed
    output = tmp_path / "export.db"
    export_dataset(fmt="sqlite", output=output, store=store)
    first_count = store.count_claims()
    run_ingest(connector_name="yaml_overrides", school="stanford", store=store, registry=registry)
    assert store.count_claims() == first_count
    store.close()
    assert output.is_file()


def test_resolve_blocks_publish_on_drift(tmp_path: Path) -> None:
    store = PlatformStore(tmp_path / "platform.db")
    previous = {"stanford": {"admissions.acceptance_rate": 0.04}}
    claims = [
        Claim(
            "stanford",
            243744,
            "Fall 2028",
            "admissions",
            "acceptance_rate",
            0.40,
            "ipeds_scorecard",
            "https://collegescorecard.ed.gov/",
            0.9,
        )
    ]
    try:
        run_resolve(release_tag="drift", store=store, claims=claims, previous=previous)
        raise AssertionError("expected drift gate to block publication")
    except RuntimeError as error:
        assert "blocked" in str(error)
    latest = store.latest_release()
    assert latest is None
    store.close()


def test_pipeline_database_url_normalizes_postgres_and_sqlite() -> None:
    assert normalize_pipeline_database_url("sqlite+aiosqlite:///./opencollege.db") == "sqlite:///./opencollege.db"
    neon = normalize_pipeline_database_url("postgres://user:pass@ep-demo.neon.tech/neondb")
    assert neon.startswith("postgresql+psycopg://")
    assert "sslmode=require" in neon


@pytest.mark.parametrize(
    "scheme", ["postgres", "postgresql", "postgresql+asyncpg", "postgresql+psycopg2", "postgresql+psycopg"]
)
def test_postgres_urls_name_the_installed_driver(scheme: str) -> None:
    url = normalize_pipeline_database_url(f"{scheme}://user:pass@localhost/opencollege?sslmode=require")
    assert url == "postgresql+psycopg://user:pass@localhost/opencollege?sslmode=require"
    assert create_engine(url).dialect.driver == "psycopg"


def test_store_schema_uses_the_column_types_the_api_expects(tmp_path: Path) -> None:
    store = PlatformStore(tmp_path / "platform.db")
    with store._engine.connect() as connection:
        claims = {row[1]: row[2] for row in connection.execute(text("PRAGMA table_info(institution_claims)"))}
        releases = {row[1]: row[2] for row in connection.execute(text("PRAGMA table_info(data_releases)"))}
    store.close()
    assert claims["quarantined"] == "BOOLEAN"
    assert claims["observed_at"].startswith("TIMESTAMP")
    assert "verified_at" in claims
    assert releases["published_at"].startswith("TIMESTAMP")
    assert "content_hash" in releases
