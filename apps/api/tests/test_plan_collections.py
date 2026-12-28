import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import inspect, select, text

from src import db as db_module
from src.modules.application_plan.models.plan import ApplicationPlanSchoolRecord, ApplicationPlanTaskRecord
from src.modules.transfer_tracker.models.transfer_plan import (
    TransferCalGetcProgressRecord,
    TransferCourseProgressRecord,
    TransferPlanSchoolRecord,
)


REGISTER_PAYLOAD = {
    "email": "collections@example.com",
    "password": "correct-horse",
    "display_name": "Ari",
    "preferred_locale": "en",
}


async def _table_names(session) -> set[str]:
    connection = await session.connection()
    return set(await connection.run_sync(lambda sync_conn: inspect(sync_conn).get_table_names()))


async def _column_names(session, table: str) -> set[str]:
    connection = await session.connection()
    return set(
        await connection.run_sync(
            lambda sync_conn: {column["name"] for column in inspect(sync_conn).get_columns(table)}
        )
    )


@pytest.mark.asyncio
async def test_application_plan_schools_are_rows(client: AsyncClient) -> None:
    setup = await client.post(
        "/api/plan/setup",
        json={
            "pathway": "direct_undergrad",
            "entry_term": "Fall 2028",
            "major_slug": "computer-science",
            "target_school_ids": ["uc-berkeley", "stanford", "mit"],
        },
    )
    assert setup.status_code == 201, setup.text
    profile_id = setup.json()["profile_id"]
    loaded = await client.get("/api/plan", params={"profile_id": profile_id})
    assert loaded.json()["target_school_ids"] == ["uc-berkeley", "stanford", "mit"]

    async with db_module.SessionLocal() as session:
        columns = await _column_names(session, "application_plans")
        assert "target_school_ids_json" not in columns
        rows = (
            await session.execute(
                select(ApplicationPlanSchoolRecord).order_by(ApplicationPlanSchoolRecord.sort_order.asc())
            )
        ).scalars().all()
        assert [row.school_id for row in rows] == ["uc-berkeley", "stanford", "mit"]
        tasks = (await session.execute(select(ApplicationPlanTaskRecord))).scalars().all()
        cited = [task for task in tasks if task.citation_source_url]
        assert cited
        assert all(task.citation_source_name and task.citation_snippet for task in cited)
        task_columns = await _column_names(session, "application_plan_tasks")
        assert "citation_json" not in task_columns


@pytest.mark.asyncio
async def test_transfer_progress_is_normalized(client: AsyncClient) -> None:
    saved = await client.put(
        "/api/transfer-tracker/progress",
        json={
            "cc_id": "de-anza",
            "major_slug": "computer-science",
            "target_school_ids": ["uc-berkeley", "uc-davis"],
            "current_gpa": 3.45,
            "completed_transferable_units": 50,
            "course_statuses": {
                "cs-prog-1": {"status": "completed", "grade": "A"},
                "calc-1": {"status": "in_progress"},
            },
            "cal_getc_statuses": {"1A": {"status": "completed"}},
        },
    )
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["target_school_ids"] == ["uc-berkeley", "uc-davis"]
    assert body["course_statuses"]["cs-prog-1"]["status"] == "completed"
    assert body["cal_getc_statuses"]["1A"]["status"] == "completed"

    async with db_module.SessionLocal() as session:
        columns = await _column_names(session, "transfer_plans")
        assert "target_school_ids_json" not in columns
        assert "course_statuses_json" not in columns
        schools = (await session.execute(select(TransferPlanSchoolRecord))).scalars().all()
        assert [row.school_id for row in sorted(schools, key=lambda row: row.sort_order)] == [
            "uc-berkeley",
            "uc-davis",
        ]
        courses = (await session.execute(select(TransferCourseProgressRecord))).scalars().all()
        by_requirement = {row.requirement_id: row for row in courses}
        assert by_requirement["cs-prog-1"].status == "completed"
        assert by_requirement["cs-prog-1"].grade == "A"
        areas = (await session.execute(select(TransferCalGetcProgressRecord))).scalars().all()
        assert {row.area_id: row.status for row in areas}["1A"] == "completed"


@pytest.mark.asyncio
async def test_legacy_json_columns_backfill_into_child_tables(tmp_path: Path) -> None:
    database_path = tmp_path / "legacy.db"
    now = datetime.now(UTC).replace(microsecond=0).isoformat()
    connection = sqlite3.connect(database_path)
    connection.executescript(
        f"""
        CREATE TABLE application_plans (
            id VARCHAR(36) PRIMARY KEY,
            profile_id VARCHAR(36) NOT NULL UNIQUE,
            user_id VARCHAR(36),
            pathway VARCHAR(32) NOT NULL,
            entry_term VARCHAR(32) NOT NULL,
            major_slug VARCHAR(64) NOT NULL,
            target_school_ids_json TEXT NOT NULL,
            cc_id VARCHAR(64),
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        );
        CREATE TABLE application_plan_tasks (
            id VARCHAR(36) PRIMARY KEY,
            plan_id VARCHAR(36) NOT NULL,
            school_id VARCHAR(64),
            template_key VARCHAR(80),
            title_en VARCHAR(240) NOT NULL,
            title_zh VARCHAR(240) NOT NULL,
            description_en TEXT NOT NULL,
            description_zh TEXT NOT NULL,
            status VARCHAR(24) NOT NULL,
            due_date DATE,
            notes TEXT NOT NULL,
            citation_json TEXT,
            sort_order INTEGER NOT NULL,
            is_custom BOOLEAN NOT NULL,
            estimated_hours FLOAT,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        );
        CREATE TABLE transfer_plans (
            id VARCHAR(36) PRIMARY KEY,
            profile_id VARCHAR(36) NOT NULL UNIQUE,
            user_id VARCHAR(36),
            cc_id VARCHAR(64) NOT NULL,
            major_slug VARCHAR(64) NOT NULL,
            target_school_ids_json TEXT NOT NULL,
            current_gpa FLOAT NOT NULL,
            completed_transferable_units FLOAT NOT NULL,
            english_completed_count INTEGER NOT NULL,
            math_completed BOOLEAN NOT NULL,
            course_statuses_json TEXT NOT NULL,
            cal_getc_statuses_json TEXT NOT NULL,
            updated_at DATETIME NOT NULL
        );
        INSERT INTO application_plans VALUES (
            'plan-1', 'profile-1', NULL, 'direct_undergrad', 'Fall 2028', 'computer-science',
            '{json.dumps(["uc-berkeley", "stanford", "uc-berkeley"])}', NULL, '{now}', '{now}'
        );
        INSERT INTO application_plan_tasks VALUES (
            'task-1', 'plan-1', 'uc-berkeley', 'uc-apply', 'Apply', '申请', '', '',
            'todo', NULL, '',
            '{json.dumps({
                "sourceName": "UC Apply",
                "sourceUrl": "https://admission.universityofcalifornia.edu/",
                "cycleYear": "Fall 2028",
                "lastVerified": "2026-12-01",
                "snippet": "Official UC application"
            })}',
            1, 0, NULL, '{now}', '{now}'
        );
        INSERT INTO transfer_plans VALUES (
            'transfer-1', 'profile-1', NULL, 'de-anza', 'computer-science',
            '{json.dumps(["uc-davis", "uc-berkeley"])}',
            3.4, 40, 1, 1,
            '{json.dumps({"cs-prog-1": {"status": "completed", "grade": "A"}, "calc-1": "in_progress"})}',
            '{json.dumps({"1A": {"status": "completed"}})}',
            '{now}'
        );
        """
    )
    connection.commit()
    connection.close()

    await db_module.engine.dispose()
    db_module.configure_engine(f"sqlite+aiosqlite:///{database_path}")
    await db_module.init_db()

    async with db_module.SessionLocal() as session:
        tables = await _table_names(session)
        assert "application_plan_schools" in tables
        school_rows = (
            await session.execute(text("SELECT school_id FROM application_plan_schools ORDER BY sort_order"))
        ).all()
        assert [row[0] for row in school_rows] == ["uc-berkeley", "stanford"]
        citation = (
            await session.execute(
                text(
                    "SELECT citation_source_name, citation_source_url FROM application_plan_tasks WHERE id = 'task-1'"
                )
            )
        ).one()
        assert citation[0] == "UC Apply"
        assert citation[1] == "https://admission.universityofcalifornia.edu/"
        transfer_schools = (
            await session.execute(text("SELECT school_id FROM transfer_plan_schools ORDER BY sort_order"))
        ).all()
        assert [row[0] for row in transfer_schools] == ["uc-davis", "uc-berkeley"]
        course = (
            await session.execute(
                text(
                    "SELECT status, grade FROM transfer_course_progress WHERE requirement_id = 'cs-prog-1'"
                )
            )
        ).one()
        assert course[0] == "completed"
        assert course[1] == "A"
        calc = (
            await session.execute(
                text("SELECT status FROM transfer_course_progress WHERE requirement_id = 'calc-1'")
            )
        ).one()
        assert calc[0] == "in_progress"
        area = (
            await session.execute(
                text("SELECT status FROM transfer_cal_getc_progress WHERE area_id = '1A'")
            )
        ).one()
        assert area[0] == "completed"
        plan_columns = await _column_names(session, "application_plans")
        assert "target_school_ids_json" not in plan_columns
        task_columns = await _column_names(session, "application_plan_tasks")
        assert "citation_json" not in task_columns
        assert "citation_source_name" in task_columns

    loaded = None
    from src.main import app

    transport = ASGITransport(app=app)
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=transport, base_url="http://test") as async_client:
            loaded = await async_client.get("/api/plan", params={"profile_id": "profile-1"})
    assert loaded is not None
    assert loaded.status_code == 200, loaded.text
    assert loaded.json()["target_school_ids"] == ["uc-berkeley", "stanford"]
    cited_tasks = [task for task in loaded.json()["tasks"] if task["id"] == "task-1"]
    assert cited_tasks
    assert cited_tasks[0]["citation"]["sourceName"] == "UC Apply"


def _legacy_schema(connection: sqlite3.Connection, *, include_child_tables: bool) -> None:
    connection.executescript(
        """
        CREATE TABLE application_plans (
            id VARCHAR(36) PRIMARY KEY,
            profile_id VARCHAR(36) NOT NULL UNIQUE,
            user_id VARCHAR(36),
            pathway VARCHAR(32) NOT NULL,
            entry_term VARCHAR(32) NOT NULL,
            major_slug VARCHAR(64) NOT NULL,
            target_school_ids_json TEXT NOT NULL,
            cc_id VARCHAR(64),
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        );
        CREATE TABLE application_plan_tasks (
            id VARCHAR(36) PRIMARY KEY,
            plan_id VARCHAR(36) NOT NULL,
            school_id VARCHAR(64),
            template_key VARCHAR(80),
            title_en VARCHAR(240) NOT NULL,
            title_zh VARCHAR(240) NOT NULL,
            description_en TEXT NOT NULL,
            description_zh TEXT NOT NULL,
            status VARCHAR(24) NOT NULL,
            due_date DATE,
            notes TEXT NOT NULL,
            citation_json TEXT,
            sort_order INTEGER NOT NULL,
            is_custom BOOLEAN NOT NULL,
            estimated_hours FLOAT,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        );
        CREATE TABLE transfer_plans (
            id VARCHAR(36) PRIMARY KEY,
            profile_id VARCHAR(36) NOT NULL UNIQUE,
            user_id VARCHAR(36),
            cc_id VARCHAR(64) NOT NULL,
            major_slug VARCHAR(64) NOT NULL,
            target_school_ids_json TEXT NOT NULL,
            current_gpa FLOAT NOT NULL,
            completed_transferable_units FLOAT NOT NULL,
            english_completed_count INTEGER NOT NULL,
            math_completed BOOLEAN NOT NULL,
            course_statuses_json TEXT NOT NULL,
            cal_getc_statuses_json TEXT NOT NULL,
            updated_at DATETIME NOT NULL
        );
        """
    )
    if include_child_tables:
        connection.executescript(
            """
            CREATE TABLE application_plan_schools (
                id VARCHAR(36) PRIMARY KEY,
                plan_id VARCHAR(36) NOT NULL,
                school_id VARCHAR(64) NOT NULL,
                sort_order INTEGER NOT NULL
            );
            CREATE TABLE transfer_plan_schools (
                id VARCHAR(36) PRIMARY KEY,
                plan_id VARCHAR(36) NOT NULL,
                school_id VARCHAR(64) NOT NULL,
                sort_order INTEGER NOT NULL
            );
            CREATE TABLE transfer_course_progress (
                id VARCHAR(36) PRIMARY KEY,
                plan_id VARCHAR(36) NOT NULL,
                requirement_id VARCHAR(64) NOT NULL,
                status VARCHAR(24) NOT NULL,
                grade VARCHAR(8)
            );
            CREATE TABLE transfer_cal_getc_progress (
                id VARCHAR(36) PRIMARY KEY,
                plan_id VARCHAR(36) NOT NULL,
                area_id VARCHAR(64) NOT NULL,
                status VARCHAR(24) NOT NULL,
                grade VARCHAR(8)
            );
            """
        )


@pytest.mark.asyncio
async def test_migration_keeps_json_when_child_table_is_missing(tmp_path: Path) -> None:
    from sqlalchemy import create_engine, inspect

    from src.schema_migrate import normalize_legacy_plan_collections

    database_path = tmp_path / "missing-child.db"
    now = datetime.now(UTC).replace(microsecond=0).isoformat()
    connection = sqlite3.connect(database_path)
    _legacy_schema(connection, include_child_tables=False)
    connection.execute(
        "INSERT INTO application_plans VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            "plan-1",
            "profile-1",
            None,
            "direct_undergrad",
            "Fall 2028",
            "computer-science",
            json.dumps(["uc-berkeley", "stanford"]),
            None,
            now,
            now,
        ),
    )
    connection.commit()
    connection.close()

    engine = create_engine(f"sqlite:///{database_path}")
    with engine.begin() as sync_connection:
        normalize_legacy_plan_collections(sync_connection)
    with engine.connect() as sync_connection:
        columns = {column["name"] for column in inspect(sync_connection).get_columns("application_plans")}
        payload = sync_connection.execute(text("SELECT target_school_ids_json FROM application_plans")).scalar_one()
    engine.dispose()
    assert "target_school_ids_json" in columns
    assert json.loads(payload) == ["uc-berkeley", "stanford"]


@pytest.mark.asyncio
async def test_migration_fills_missing_schools_before_dropping_json(tmp_path: Path) -> None:
    from sqlalchemy import create_engine, inspect

    from src.schema_migrate import normalize_legacy_plan_collections

    database_path = tmp_path / "partial-child.db"
    now = datetime.now(UTC).replace(microsecond=0).isoformat()
    connection = sqlite3.connect(database_path)
    _legacy_schema(connection, include_child_tables=True)
    connection.execute(
        "INSERT INTO application_plans VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            "plan-1",
            "profile-1",
            None,
            "direct_undergrad",
            "Fall 2028",
            "computer-science",
            json.dumps(["uc-berkeley", "stanford"]),
            None,
            now,
            now,
        ),
    )
    connection.execute(
        "INSERT INTO application_plan_schools VALUES (?, ?, ?, ?)",
        ("school-1", "plan-1", "uc-berkeley", 0),
    )
    connection.commit()
    connection.close()

    engine = create_engine(f"sqlite:///{database_path}")
    with engine.begin() as sync_connection:
        normalize_legacy_plan_collections(sync_connection)
    with engine.connect() as sync_connection:
        schools = [
            row[0]
            for row in sync_connection.execute(
                text("SELECT school_id FROM application_plan_schools ORDER BY sort_order")
            )
        ]
        columns = {column["name"] for column in inspect(sync_connection).get_columns("application_plans")}
    engine.dispose()
    assert schools == ["uc-berkeley", "stanford"]
    assert "target_school_ids_json" not in columns


@pytest.mark.asyncio
async def test_empty_citation_fields_survive_migration(tmp_path: Path) -> None:
    database_path = tmp_path / "empty-citation.db"
    now = datetime.now(UTC).replace(microsecond=0).isoformat()
    connection = sqlite3.connect(database_path)
    _legacy_schema(connection, include_child_tables=False)
    connection.execute(
        "INSERT INTO application_plans VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            "plan-1",
            "profile-1",
            None,
            "direct_undergrad",
            "Fall 2028",
            "computer-science",
            json.dumps(["uc-berkeley"]),
            None,
            now,
            now,
        ),
    )
    connection.execute(
        """
        INSERT INTO application_plan_tasks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "task-1",
            "plan-1",
            "uc-berkeley",
            "uc-apply",
            "Apply",
            "申请",
            "",
            "",
            "todo",
            None,
            "",
            json.dumps(
                {
                    "sourceName": "UC Apply",
                    "sourceUrl": "https://admission.universityofcalifornia.edu/",
                    "cycleYear": "Fall 2028",
                    "lastVerified": "2026-12-01",
                    "snippet": "",
                }
            ),
            1,
            0,
            None,
            now,
            now,
        ),
    )
    connection.commit()
    connection.close()

    await db_module.engine.dispose()
    db_module.configure_engine(f"sqlite+aiosqlite:///{database_path}")
    await db_module.init_db()

    async with db_module.SessionLocal() as session:
        citation = (
            await session.execute(
                text(
                    "SELECT citation_source_name, citation_snippet FROM application_plan_tasks WHERE id = 'task-1'"
                )
            )
        ).one()
        assert citation[0] == "UC Apply"
        assert citation[1] == ""

    from src.main import app

    transport = ASGITransport(app=app)
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=transport, base_url="http://test") as async_client:
            loaded = await async_client.get("/api/plan", params={"profile_id": "profile-1"})
    assert loaded.status_code == 200, loaded.text
    cited = next(task for task in loaded.json()["tasks"] if task["id"] == "task-1")
    assert cited["citation"]["snippet"] == ""


@pytest.mark.asyncio
async def test_restore_writes_child_rows_back_into_json_columns(tmp_path: Path) -> None:
    from sqlalchemy import create_engine

    from src.schema_migrate import restore_legacy_plan_collections

    database_path = tmp_path / "restore.db"
    connection = sqlite3.connect(database_path)
    connection.executescript(
        """
        CREATE TABLE application_plans (
            id VARCHAR(36) PRIMARY KEY,
            target_school_ids_json TEXT NOT NULL DEFAULT '[]'
        );
        CREATE TABLE application_plan_schools (
            id VARCHAR(36) PRIMARY KEY,
            plan_id VARCHAR(36) NOT NULL,
            school_id VARCHAR(64) NOT NULL,
            sort_order INTEGER NOT NULL
        );
        CREATE TABLE application_plan_tasks (
            id VARCHAR(36) PRIMARY KEY,
            citation_json TEXT,
            citation_source_name VARCHAR(256),
            citation_source_url TEXT,
            citation_cycle_year VARCHAR(32),
            citation_last_verified VARCHAR(32),
            citation_snippet TEXT
        );
        CREATE TABLE transfer_plans (
            id VARCHAR(36) PRIMARY KEY,
            target_school_ids_json TEXT NOT NULL DEFAULT '[]',
            course_statuses_json TEXT NOT NULL DEFAULT '{}',
            cal_getc_statuses_json TEXT NOT NULL DEFAULT '{}'
        );
        CREATE TABLE transfer_plan_schools (
            id VARCHAR(36) PRIMARY KEY,
            plan_id VARCHAR(36) NOT NULL,
            school_id VARCHAR(64) NOT NULL,
            sort_order INTEGER NOT NULL
        );
        CREATE TABLE transfer_course_progress (
            id VARCHAR(36) PRIMARY KEY,
            plan_id VARCHAR(36) NOT NULL,
            requirement_id VARCHAR(64) NOT NULL,
            status VARCHAR(24) NOT NULL,
            grade VARCHAR(8)
        );
        CREATE TABLE transfer_cal_getc_progress (
            id VARCHAR(36) PRIMARY KEY,
            plan_id VARCHAR(36) NOT NULL,
            area_id VARCHAR(64) NOT NULL,
            status VARCHAR(24) NOT NULL,
            grade VARCHAR(8)
        );
        INSERT INTO application_plans (id) VALUES ('plan-1');
        INSERT INTO application_plan_schools VALUES ('s1', 'plan-1', 'stanford', 1);
        INSERT INTO application_plan_schools VALUES ('s0', 'plan-1', 'uc-berkeley', 0);
        INSERT INTO application_plan_tasks VALUES (
            'task-1', NULL, 'UC Apply', 'https://example.com', 'Fall 2028', '2026-12-01', ''
        );
        INSERT INTO transfer_plans (id) VALUES ('transfer-1');
        INSERT INTO transfer_plan_schools VALUES ('ts1', 'transfer-1', 'uc-davis', 0);
        INSERT INTO transfer_course_progress VALUES ('c1', 'transfer-1', 'cs-prog-1', 'completed', 'A');
        INSERT INTO transfer_cal_getc_progress VALUES ('g1', 'transfer-1', '1A', 'completed', NULL);
        """
    )
    connection.commit()
    connection.close()

    engine = create_engine(f"sqlite:///{database_path}")
    with engine.begin() as sync_connection:
        restore_legacy_plan_collections(sync_connection)
    with engine.connect() as sync_connection:
        schools = sync_connection.execute(text("SELECT target_school_ids_json FROM application_plans")).scalar_one()
        citation = sync_connection.execute(text("SELECT citation_json FROM application_plan_tasks")).scalar_one()
        transfer_schools = sync_connection.execute(text("SELECT target_school_ids_json FROM transfer_plans")).scalar_one()
        courses = sync_connection.execute(text("SELECT course_statuses_json FROM transfer_plans")).scalar_one()
        areas = sync_connection.execute(text("SELECT cal_getc_statuses_json FROM transfer_plans")).scalar_one()
    engine.dispose()
    assert json.loads(schools) == ["uc-berkeley", "stanford"]
    assert json.loads(citation)["snippet"] == ""
    assert json.loads(transfer_schools) == ["uc-davis"]
    assert json.loads(courses)["cs-prog-1"] == {"status": "completed", "grade": "A"}
    assert json.loads(areas)["1A"]["status"] == "completed"


@pytest.mark.asyncio
async def test_oversized_school_and_status_keys_return_422(client: AsyncClient) -> None:
    too_long = "x" * 65
    plan = await client.post(
        "/api/plan/setup",
        json={
            "pathway": "direct_undergrad",
            "entry_term": "Fall 2028",
            "major_slug": "computer-science",
            "target_school_ids": [too_long],
        },
    )
    progress = await client.put(
        "/api/transfer-tracker/progress",
        json={
            "cc_id": "de-anza",
            "major_slug": "computer-science",
            "target_school_ids": ["uc-berkeley"],
            "current_gpa": 3.4,
            "completed_transferable_units": 40,
            "course_statuses": {too_long: {"status": "completed", "grade": "A"}},
            "cal_getc_statuses": {},
        },
    )
    assert plan.status_code == 422
    assert progress.status_code == 422
