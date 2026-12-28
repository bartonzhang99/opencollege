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
