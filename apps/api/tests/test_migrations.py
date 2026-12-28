"""Alembic owns the schema. Every database we have ever created must reach the current one."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, text

from src import db
from src.migrations import ALEMBIC_INI, migration_connection
from tests.conftest import TEST_POSTGRES_URL

FIXTURES = Path(__file__).parent / "fixtures"

ROWS = (
    "INSERT INTO users (id, email, preferred_locale, plan_tier, counselor_queries_used, is_active, created_at,"
    " updated_at) VALUES ('u1', 'student@example.com', 'en', 'free', 2, true, '2026-01-01', '2026-01-01')",
    "INSERT INTO student_profiles (id, user_id, payload, created_at, updated_at)"
    " VALUES ('p1', 'u1', '{}', '2026-01-01', '2026-01-01')",
    "INSERT INTO school_portfolios (id, profile_id, user_id, name_en, name_zh, pathway, entry_term, major_slug,"
    " sort_order, created_at, updated_at) VALUES ('f1', 'p1', 'u1', 'Mine', 'Mine', 'ca_cc_transfer', 'Fall 2028',"
    " 'computer-science', 0, '2026-01-01', '2026-01-01')",
    "INSERT INTO transfer_plans (id, profile_id, user_id, cc_id, major_slug, target_school_ids_json, current_gpa,"
    " completed_transferable_units, english_completed_count, math_completed, course_statuses_json,"
    " cal_getc_statuses_json, updated_at) VALUES ('t1', 'p1', 'u1', 'de-anza', 'computer-science', '[]', 3.5, 30, 1,"
    " true, '{}', '{}', '2026-01-01')",
)


@pytest.fixture
async def empty_database(database_url: str):
    await db.engine.dispose()
    db.configure_engine(database_url)
    yield
    await db.engine.dispose()


def _check(connection: Connection) -> None:
    config = Config(str(ALEMBIC_INI))
    config.attributes["connection"] = connection
    command.check(config)


async def _assert_models_match_database() -> None:
    async with db.engine.begin() as connection:
        await connection.run_sync(_check)


async def _run_script(sql: str) -> None:
    async with db.engine.connect() as connection:
        raw = await connection.get_raw_connection()
        assert raw.driver_connection is not None
        if TEST_POSTGRES_URL:
            await raw.driver_connection.execute(sql)
        else:
            await raw.driver_connection.executescript(sql)


async def test_migrations_build_the_schema_the_models_describe(empty_database: None) -> None:
    await db.init_db()
    await _assert_models_match_database()


async def test_database_from_before_alembic_keeps_its_rows(empty_database: None) -> None:
    dialect = "postgresql" if TEST_POSTGRES_URL else "sqlite"
    await _run_script((FIXTURES / f"schema_before_alembic.{dialect}.sql").read_text(encoding="utf-8"))
    async with db.engine.begin() as connection:
        for statement in ROWS:
            await connection.execute(text(statement))
    await db.init_db()
    await db.init_db()
    await _assert_models_match_database()
    async with db.engine.connect() as connection:
        saved = await connection.execute(
            text(
                "SELECT u.email, u.counselor_queries_used, f.name_en, t.current_gpa FROM users u"
                " JOIN student_profiles p ON p.user_id = u.id JOIN school_portfolios f ON f.profile_id = p.id"
                " JOIN transfer_plans t ON t.profile_id = p.id"
            )
        )
        assert tuple(saved.one()) == ("student@example.com", 2, "Mine", 3.5)


@pytest.mark.skipif(not TEST_POSTGRES_URL, reason="needs TEST_POSTGRES_URL")
async def test_columns_from_the_first_pipeline_versions_are_converted(empty_database: None) -> None:
    await _run_script(
        """
        CREATE TABLE institution_claims (
            id TEXT PRIMARY KEY, snapshot_id TEXT NOT NULL, institution_slug TEXT NOT NULL, ipeds_unitid INTEGER,
            cycle_year TEXT, domain TEXT NOT NULL, field_key TEXT NOT NULL, value_json TEXT NOT NULL,
            source_tier TEXT NOT NULL, source_url TEXT NOT NULL, confidence REAL NOT NULL, observed_at TEXT NOT NULL,
            verified_by TEXT, quarantined INTEGER NOT NULL, quarantine_reason TEXT,
            UNIQUE (snapshot_id, institution_slug, domain, field_key)
        );
        CREATE TABLE source_snapshots (
            id TEXT PRIMARY KEY, connector_id TEXT NOT NULL, external_id TEXT NOT NULL, source_url TEXT NOT NULL,
            content_sha256 TEXT NOT NULL, http_status INTEGER NOT NULL, parser_version TEXT NOT NULL,
            fetched_at TEXT NOT NULL, raw_payload TEXT NOT NULL, UNIQUE (connector_id, external_id, content_sha256)
        );
        INSERT INTO source_snapshots VALUES ('s', 'c', 'e', 'u', 'h', 200, '1', '2026-12-20T10:00:00+00:00', '{}');
        INSERT INTO institution_claims VALUES ('c', 's', 'mit', 1, NULL, 'profile', 'city', '""', 'x', 'u', 1,
            '2026-12-20T10:00:00+00:00', NULL, 1, NULL);
        """
    )
    await db.init_db()
    async with db.engine.connect() as connection:
        row = (await connection.execute(text("SELECT quarantined, observed_at FROM institution_claims"))).one()
    assert row.quarantined is True
    assert row.observed_at.isoformat() == "2026-12-20T10:00:00+00:00"


async def test_release_older_than_the_database_still_starts(
    empty_database: None, caplog: pytest.LogCaptureFixture
) -> None:
    await db.init_db()
    async with db.engine.begin() as connection:
        await connection.execute(text("UPDATE alembic_version SET version_num = '9999_future'"))
    await db.init_db()
    assert "9999_future is newer than this release" in caplog.text


async def test_unknown_table_layout_stops_the_upgrade(empty_database: None) -> None:
    await _run_script("CREATE TABLE student_profiles (id VARCHAR(36) PRIMARY KEY, payload TEXT NOT NULL);")
    with pytest.raises(RuntimeError, match="student_profiles has no created_at column"):
        await db.init_db()


async def test_latest_migration_can_be_reversed_and_reapplied(empty_database: None) -> None:
    def downgrade(connection: Connection) -> None:
        config = Config(str(ALEMBIC_INI))
        config.attributes["connection"] = connection
        command.downgrade(config, "-1")

    await db.init_db()
    async with db.engine.begin() as connection:
        for statement in ROWS:
            await connection.execute(text(statement))
    async with migration_connection(db.engine) as connection:
        await connection.run_sync(downgrade)
    await db.init_db()
    await _assert_models_match_database()
    async with db.engine.connect() as connection:
        assert (await connection.execute(text("SELECT count(*) FROM school_portfolios"))).scalar_one() == 1
