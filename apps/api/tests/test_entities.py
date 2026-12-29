from datetime import UTC, datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError, StatementError

from src import db
from src.modules.application_plan.models import ApplicationPlanRecord, ApplicationPlanTaskRecord
from src.modules.auth.models import User
from src.modules.portfolios.models import (
    PortfolioActivityDayRecord,
    PortfolioSchoolRecord,
    PortfolioStepRecord,
    SchoolPortfolioRecord,
)
from src.modules.transfer_tracker.models import TransferPlanRecord

STUDENT_TABLES = (
    ApplicationPlanRecord,
    ApplicationPlanTaskRecord,
    PortfolioActivityDayRecord,
    PortfolioSchoolRecord,
    PortfolioStepRecord,
    SchoolPortfolioRecord,
    TransferPlanRecord,
)


async def _signed_in_student(client: AsyncClient) -> str:
    """Create one row or more in every student table, and return the user id."""
    account = await client.post(
        "/api/auth/register", json={"email": "owner@example.com", "password": "long-password-1"}
    )
    headers = {"Authorization": f"Bearer {account.json()['access_token']}"}
    dashboard = (await client.get("/api/portfolios", headers=headers)).json()
    url = f"/api/portfolios/{dashboard['portfolios'][0]['id']}"
    step = (await client.get(url, headers=headers)).json()["steps"][0]
    done = await client.patch(f"{url}/steps/{step['id']}", json={"status": "done"}, headers=headers)
    plan = await client.post(
        "/api/plan/setup",
        json={
            "pathway": "direct_undergrad",
            "entry_term": "Fall 2028",
            "major_slug": "computer-science",
            "target_school_ids": ["uc-berkeley"],
        },
        headers=headers,
    )
    transfer = await client.put(
        "/api/transfer-tracker/progress",
        json={
            "cc_id": "de-anza",
            "major_slug": "computer-science",
            "target_school_ids": ["uc-davis"],
            "current_gpa": 3.5,
            "completed_transferable_units": 10,
        },
        headers=headers,
    )
    assert [done.status_code, plan.status_code, transfer.status_code] == [200, 201, 200]
    return (await client.get("/api/auth/me", headers=headers)).json()["id"]


async def _row_counts() -> dict[str, int]:
    async with db.SessionLocal() as session:
        return {
            model.__tablename__: (await session.execute(select(func.count()).select_from(model))).scalar_one()
            for model in STUDENT_TABLES
        }


async def test_deleting_a_user_deletes_everything_they_own(client: AsyncClient) -> None:
    user_id = await _signed_in_student(client)
    assert all(count > 0 for count in (await _row_counts()).values())
    async with db.SessionLocal() as session:
        await session.execute(text("DELETE FROM users WHERE id = :id"), {"id": user_id})
        await session.commit()
    assert set((await _row_counts()).values()) == {0}


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE portfolio_steps SET status = 'banana'",
        "UPDATE users SET plan_tier = 'banana'",
        "UPDATE transfer_plans SET profile_id = 'missing'",
    ],
)
async def test_database_rejects_values_the_code_does_not_know(client: AsyncClient, statement: str) -> None:
    await _signed_in_student(client)
    async with db.SessionLocal() as session:
        with pytest.raises(IntegrityError):
            await session.execute(text(statement))


async def test_timestamps_are_utc_and_updated_at_moves_by_itself(client: AsyncClient) -> None:
    user_id = await _signed_in_student(client)
    pacific = timezone(timedelta(hours=-8))
    async with db.SessionLocal() as session:
        user = await session.get_one(User, user_id)
        before = user.updated_at
        user.display_name = "New name"
        user.created_at = datetime(2026, 1, 1, 16, tzinfo=pacific)
        await session.commit()
    async with db.SessionLocal() as session:
        user = await session.get_one(User, user_id)
        assert user.updated_at > before
        assert user.created_at == datetime(2026, 1, 2, tzinfo=UTC)
        assert user.created_at.utcoffset() == timedelta(0)
        user.created_at = datetime(2026, 1, 1)
        with pytest.raises(StatementError, match="time zone"):
            await session.flush()
