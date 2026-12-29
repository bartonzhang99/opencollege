"""Transfer plan schools and progress live in tables. The JSON columns are only kept for a rollback."""

import asyncio
import json
import logging
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from httpx import AsyncClient
from sqlalchemy import Connection, select, text

from src import db
from src.migrations import ALEMBIC_INI, migration_connection
from src.modules.transfer_tracker.models.transfer_plan import (
    TransferPlanRecord,
    TransferPlanRequirementHistory,
    TransferPlanSchoolHistory,
)
from src.modules.transfer_tracker.repository import TransferPlanRepository
from src.shared.history import delete_tracked

URL = "/api/transfer-tracker/progress"
PLAN = {
    "cc_id": "de-anza",
    "major_slug": "computer-science",
    "target_school_ids": ["uc-davis", "uc-berkeley"],
    "current_gpa": 3.5,
    "completed_transferable_units": 10,
    "course_statuses": {"calc-1": {"status": "in_progress"}, "cs-prog-1": {"status": "completed", "grade": "A"}},
    "cal_getc_statuses": {"1A": {"status": "completed"}},
}
SAVED = ("target_school_ids", "course_statuses", "cal_getc_statuses")


async def _save(client: AsyncClient, profile_id: str | None = None, **changes: Any) -> dict[str, Any]:
    response = await client.put(URL, json={**PLAN, "profile_id": profile_id, **changes})
    assert response.status_code == 200, response.text
    return response.json()


async def _load(client: AsyncClient, profile_id: str) -> dict[str, Any]:
    response = await client.get("/api/transfer-tracker/plan", params={"profile_id": profile_id})
    assert response.status_code == 200, response.text
    return response.json()


async def _execute(sql: str, **values: object) -> list[Any]:
    async with db.engine.begin() as connection:
        result = await connection.execute(text(sql), values)
        return list(result.all()) if result.returns_rows else []


async def _migrate(step: Any, revision: str) -> None:
    def run(connection: Connection) -> None:
        config = Config(str(ALEMBIC_INI))
        config.attributes["connection"] = connection
        step(config, revision)

    async with migration_connection(db.engine) as connection:
        await connection.run_sync(run)


async def test_plan_is_read_from_the_tables(client: AsyncClient) -> None:
    saved = await _save(client)
    await _execute(
        "UPDATE transfer_plans SET target_school_ids_json = '[]', course_statuses_json = '{}',"
        " cal_getc_statuses_json = '{}'"
    )
    loaded = await _load(client, saved["profile_id"])
    assert loaded["target_school_ids"] == ["uc-davis", "uc-berkeley"]
    assert loaded["course_statuses"] == {
        "calc-1": {"status": "in_progress", "grade": None},
        "cs-prog-1": {"status": "completed", "grade": "A"},
    }
    assert loaded["cal_getc_statuses"] == {"1A": {"status": "completed", "grade": None}}


async def test_save_replaces_schools_and_progress_and_keeps_history(client: AsyncClient) -> None:
    profile_id = (await _save(client))["profile_id"]
    changes: dict[str, Any] = {
        "target_school_ids": ["ucla", "uc-davis"],
        "course_statuses": {"calc-1": {"status": "completed", "grade": "B"}, "calc-2": {"status": "in_progress"}},
    }
    await _save(client, profile_id, **changes)
    await _save(client, profile_id, **changes)
    loaded = await _load(client, profile_id)
    assert loaded["target_school_ids"] == ["ucla", "uc-davis"]
    assert {key: item["status"] for key, item in loaded["course_statuses"].items()} == {
        "calc-1": "completed",
        "calc-2": "in_progress",
    }
    async with db.SessionLocal() as session:
        schools = (await session.execute(select(TransferPlanSchoolHistory))).scalars().all()
        requirements = (await session.execute(select(TransferPlanRequirementHistory))).scalars().all()
    # The third save changed nothing, so it added no history.
    assert {(row.operation, row.snapshot["school_id"]) for row in schools} == {
        ("update", "uc-davis"),
        ("delete", "uc-berkeley"),
    }
    assert sorted((row.operation, row.snapshot["requirement_key"], row.snapshot["status"]) for row in requirements) == [
        ("delete", "cs-prog-1", "completed"),
        ("update", "calc-1", "in_progress"),
    ]
    assert len(schools) == 2
    assert {row.profile_id for row in [*schools, *requirements]} == {profile_id}


async def test_parallel_saves_of_one_plan_all_succeed(client: AsyncClient) -> None:
    profile_id = (await _save(client, course_statuses={}))["profile_id"]
    keys = [f"course-{number}" for number in range(6)]
    await asyncio.gather(
        *(
            _save(client, profile_id, course_statuses={"calc-1": {"status": "completed"}, key: {"status": "completed"}})
            for key in keys
        )
    )
    # The last save wins as a whole. Two saves are never mixed.
    courses = (await _load(client, profile_id))["course_statuses"]
    assert len(courses) == 2
    assert "calc-1" in courses


async def test_save_after_a_newer_save_still_wins(client: AsyncClient) -> None:
    profile_id = (await _save(client))["profile_id"]
    async with db.SessionLocal() as session:
        plans = TransferPlanRepository(session)
        plan = await plans.find_by_profile_id(profile_id)
        assert plan is not None
        # Another request changes a row that this session has already loaded.
        await _save(client, profile_id, course_statuses={"calc-1": {"status": "completed"}})
        await plans.update(plan)
        await session.commit()
    loaded = await _load(client, profile_id)
    assert {key: item["status"] for key, item in loaded["course_statuses"].items()} == {
        "calc-1": "in_progress",
        "cs-prog-1": "completed",
    }


@pytest.mark.parametrize(
    "statuses",
    [
        {"x" * 65: {"status": "completed"}},
        {"": {"status": "completed"}},
        {"a\x00b": {"status": "completed"}},
        {"calc-1": {"status": "completed", "grade": "A\x00"}},
        {f"c{number}": {"status": "completed"} for number in range(201)},
    ],
    ids=["long key", "empty key", "control character", "grade", "too many"],
)
async def test_progress_that_cannot_be_stored_is_refused(client: AsyncClient, statuses: dict[str, Any]) -> None:
    for field in ("course_statuses", "cal_getc_statuses"):
        assert (await client.put(URL, json={**PLAN, field: statuses})).status_code == 422


async def test_downgrade_and_upgrade_keep_every_plan(client: AsyncClient) -> None:
    saved = await _save(client)
    await _migrate(command.downgrade, "0006_token_version")
    await _migrate(command.upgrade, "head")
    loaded = await _load(client, saved["profile_id"])
    assert {field: loaded[field] for field in SAVED} == {field: saved[field] for field in SAVED}


async def test_migration_skips_values_that_do_not_fit(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    good, broken = (await _save(client))["profile_id"], (await _save(client))["profile_id"]
    await _migrate(command.downgrade, "0006_token_version")
    courses = json.dumps(
        {
            "calc-1": "completed",
            "calc-2": {"status": "banana", "grade": 4},
            "x" * 70: {"status": "completed"},
            "nul\x00": {"status": "completed"},
            "calc-3": {"status": "completed", "grade": "far too long"},
            "calc-4": 7,
        }
    )
    await _execute(
        "UPDATE transfer_plans SET course_statuses_json = :courses, target_school_ids_json = :schools"
        " WHERE profile_id = :id",
        courses=courses,
        schools='["ucla", "ucla", 5]',
        id=good,
    )
    await _execute(
        "UPDATE transfer_plans SET course_statuses_json = '{\"calc-1\": ' WHERE profile_id = :id", id=broken
    )
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        await _migrate(command.upgrade, "head")

    loaded = await _load(client, good)
    assert loaded["target_school_ids"] == ["ucla"]
    assert loaded["course_statuses"] == {
        "calc-1": {"status": "completed", "grade": None},
        "calc-2": {"status": "not_started", "grade": None},
    }
    assert (await _load(client, broken))["course_statuses"] == {}
    assert "skipped 4 values of course_statuses_json" in caplog.text
    assert "1 unknown statuses of course_statuses_json" in caplog.text
    assert "course_statuses_json is unreadable" in caplog.text
    # Nothing is lost: the original text is still there.
    kept = {row[0] for row in await _execute("SELECT course_statuses_json FROM transfer_plans")}
    assert kept == {courses, '{"calc-1": '}

    # Signing in changes the owner of the plan, and must not overwrite that text.
    account = await client.post(
        "/api/auth/register",
        json={"email": "a@example.com", "password": "long-password-1", "claim_profile_id": broken},
    )
    headers = {"Authorization": f"Bearer {account.json()['access_token']}"}
    assert (await client.get("/api/transfer-tracker/plan", headers=headers)).json()["profile_id"] == broken
    owned = await _execute("SELECT course_statuses_json FROM transfer_plans WHERE user_id IS NOT NULL")
    assert [row[0] for row in owned] == ['{"calc-1": ']


async def test_deleting_a_plan_keeps_the_history_of_its_rows(client: AsyncClient) -> None:
    profile_id = (await _save(client))["profile_id"]
    async with db.SessionLocal() as session:
        await delete_tracked(session, TransferPlanRecord, TransferPlanRecord.profile_id == profile_id)
        await session.commit()
        schools = (await session.execute(select(TransferPlanSchoolHistory))).scalars().all()
        requirements = (await session.execute(select(TransferPlanRequirementHistory))).scalars().all()
    assert (len(schools), len(requirements)) == (2, 3)
    assert {(row.operation, row.profile_id) for row in [*schools, *requirements]} == {("delete", profile_id)}


async def test_blank_grade_is_saved_as_no_grade(client: AsyncClient) -> None:
    saved = await _save(client, course_statuses={"calc-1": {"status": "completed", "grade": "  "}})
    assert saved["course_statuses"]["calc-1"]["grade"] is None
