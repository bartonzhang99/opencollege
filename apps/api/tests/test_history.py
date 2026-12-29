import asyncio
import json
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import delete, select, text, update

from src import db
from src.models.ids import utcnow
from src.models.orm import StudentProfileHistory
from src.modules.auth.models.user import User, UserHistory
from src.modules.portfolios.models.portfolio import (
    PortfolioSchoolHistory,
    PortfolioStepHistory,
    PortfolioStepRecord,
    SchoolPortfolioHistory,
)
from src.modules.transfer_tracker.models.transfer_plan import TransferPlanHistory
from src.repositories.history import HistoryRepository
from src.shared.history import HistoryEntity
from tests.test_concurrency import PROFILE


async def _rows(model: type[HistoryEntity]) -> list[Any]:
    async with db.SessionLocal() as session:
        return list((await session.execute(select(model).order_by(model.entity_id, model.version))).scalars())


async def _student(client: AsyncClient) -> tuple[dict[str, str], str, str]:
    """Return the auth headers, the user id and the URL of a portfolio."""
    account = await client.post(
        "/api/auth/register", json={"email": "owner@example.com", "password": "long-password-1"}
    )
    headers = {"Authorization": f"Bearer {account.json()['access_token']}"}
    user_id = (await client.get("/api/auth/me", headers=headers)).json()["id"]
    dashboard = (await client.get("/api/portfolios", headers=headers)).json()
    return headers, user_id, f"/api/portfolios/{dashboard['portfolios'][0]['id']}"


async def test_step_history_keeps_every_old_version(client: AsyncClient) -> None:
    headers, user_id, url = await _student(client)
    step = (await client.get(url, headers=headers)).json()["steps"][0]
    for status in ("in_progress", "done", "done"):
        response = await client.patch(f"{url}/steps/{step['id']}", json={"status": status}, headers=headers)
        assert response.status_code == 200

    rows = [row for row in await _rows(PortfolioStepHistory) if row.entity_id == step["id"]]
    # Saving "done" twice changes nothing the second time.
    assert [(row.version, row.operation, row.snapshot["status"]) for row in rows] == [
        (1, "update", "todo"),
        (2, "update", "in_progress"),
    ]
    assert {row.changed_by for row in rows} == {user_id}
    assert rows[0].snapshot["title_en"] == step["title"]["en"]


async def test_deleted_portfolio_can_be_read_back_from_history(client: AsyncClient) -> None:
    headers, _, url = await _student(client)
    before = (await client.get(url, headers=headers)).json()
    assert (await client.delete(url, headers=headers)).status_code == 200

    portfolios = [row for row in await _rows(SchoolPortfolioHistory) if row.operation == "delete"]
    steps = [row for row in await _rows(PortfolioStepHistory) if row.operation == "delete"]
    schools = [row for row in await _rows(PortfolioSchoolHistory) if row.operation == "delete"]
    assert [row.entity_id for row in portfolios] == [url.rsplit("/", 1)[1]]
    assert {row.entity_id for row in steps} >= {step["id"] for step in before["steps"]}
    assert schools
    assert {row.profile_id for row in [*steps, *schools]} == {portfolios[0].profile_id}


async def test_transfer_progress_keeps_history(client: AsyncClient) -> None:
    headers, user_id, _ = await _student(client)
    progress = {
        "cc_id": "de-anza",
        "major_slug": "computer-science",
        "target_school_ids": ["uc-davis"],
        "current_gpa": 3.5,
        "completed_transferable_units": 10,
    }
    for gpa in (3.5, 2.0):
        saved = await client.put(
            "/api/transfer-tracker/progress", json={**progress, "current_gpa": gpa}, headers=headers
        )
        assert saved.status_code == 200
    rows = await _rows(TransferPlanHistory)
    assert [(row.snapshot["current_gpa"], row.changed_by) for row in rows] == [(3.5, user_id)]


async def test_profile_history_keeps_edits_and_the_claim(client: AsyncClient) -> None:
    created = (await client.post("/api/profiles", json=PROFILE)).json()
    edited = await client.post(
        "/api/profiles", json={**PROFILE, "gpa": 2.5}, headers={"X-Profile-Id": created["id"]}
    )
    assert edited.json()["id"] == created["id"]
    account = await client.post(
        "/api/auth/register",
        json={"email": "owner@example.com", "password": "long-password-1", "claim_profile_id": created["id"]},
    )
    assert account.status_code == 201
    rows = await _rows(StudentProfileHistory)
    assert [json.loads(row.snapshot["payload"])["gpa"] for row in rows] == [PROFILE["gpa"], 2.5]
    assert [row.snapshot["user_id"] for row in rows] == [None, None]


async def test_expired_row_must_be_loaded_again_before_a_change(client: AsyncClient) -> None:
    _, user_id, _ = await _student(client)
    async with db.SessionLocal() as session:
        user = await session.get_one(User, user_id)
        session.expire(user)
        user.is_active = False
        with pytest.raises(RuntimeError, match="Load User.is_active before changing it"):
            await session.flush()
        await session.rollback()
        # A rollback expires every row. Repositories select the row first, which loads it again.
        user = (await session.execute(select(User).where(User.id == user_id))).scalar_one()
        user.is_active = False
        await session.commit()
    assert [row.snapshot["is_active"] for row in await _rows(UserHistory)] == [True]


async def test_user_history_holds_only_the_plan_tier_and_active_status(client: AsyncClient) -> None:
    _, user_id, _ = await _student(client)
    async with db.SessionLocal() as session:
        user = await session.get_one(User, user_id)
        user.display_name = "New name"
        user.password_hash = "new-hash"
        await session.commit()
        assert await _rows(UserHistory) == []
        user.is_active = False
        await session.commit()
    assert [row.snapshot for row in await _rows(UserHistory)] == [{"plan_tier": "free", "is_active": True}]


async def test_history_is_rolled_back_with_the_change(client: AsyncClient) -> None:
    _, user_id, _ = await _student(client)
    async with db.SessionLocal() as session:
        (await session.get_one(User, user_id)).is_active = False
        await session.flush()
        await session.rollback()
    assert await _rows(UserHistory) == []


async def test_parallel_changes_get_separate_versions(client: AsyncClient) -> None:
    headers, _, url = await _student(client)
    step = (await client.get(url, headers=headers)).json()["steps"][0]
    responses = await asyncio.gather(
        *(
            client.patch(f"{url}/steps/{step['id']}", json={"status": status}, headers=headers)
            for status in ("in_progress", "done", "todo", "in_progress")
        )
    )
    assert {response.status_code for response in responses} == {200}
    versions = [row.version for row in await _rows(PortfolioStepHistory) if row.entity_id == step["id"]]
    assert versions == list(range(1, len(versions) + 1))


async def test_deleting_an_account_erases_its_history(client: AsyncClient) -> None:
    headers, user_id, url = await _student(client)
    await client.delete(url, headers=headers)
    async with db.SessionLocal() as session:
        user = await session.get_one(User, user_id)
        user.is_active = False
        await session.commit()
        await session.delete(user)
        await session.commit()
    for model in (UserHistory, StudentProfileHistory, SchoolPortfolioHistory, PortfolioStepHistory):
        assert await _rows(model) == []


async def test_bulk_changes_to_tracked_tables_are_rejected(client: AsyncClient) -> None:
    async with db.SessionLocal() as session:
        for statement in (delete(PortfolioStepRecord), update(PortfolioStepRecord).values(status="done")):
            with pytest.raises(RuntimeError, match="PortfolioStepRecord keeps history"):
                await session.execute(statement)


async def test_old_history_is_purged(client: AsyncClient) -> None:
    headers, _, url = await _student(client)
    await client.delete(url, headers=headers)
    async with db.SessionLocal() as session:
        await session.execute(
            text("UPDATE portfolio_steps_history SET created_at = :old").bindparams(
                old=utcnow() - timedelta(days=31)
            )
        )
        await HistoryRepository(session).delete_older_than(utcnow() - timedelta(days=30))
        await session.commit()
    assert await _rows(PortfolioStepHistory) == []
    assert await _rows(SchoolPortfolioHistory)
