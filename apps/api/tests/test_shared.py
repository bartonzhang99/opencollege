from dataclasses import replace
from datetime import date

import pytest
from httpx import AsyncClient

from src import db
from src.models.ids import new_uuid, utcnow
from src.modules.application_plan.dtos.plan import ApplicationPlanDto, ApplicationPlanTaskDto
from src.modules.application_plan.repository import ApplicationPlanRepository, ApplicationPlanTaskRepository
from src.modules.auth.repository import UserRepository
from src.modules.auth.service import AuthService
from src.services.rate_limit import CounselorRateLimitExceeded
from src.shared.citation import CitationDto
from src.shared.localized import LocalizedTextDto
from src.shared.parsing import parse_string_list
from src.shared.unit_of_work import unit_of_work
from tests.test_concurrency import PROFILE


async def test_unit_of_work_commits_or_rolls_back_everything(client: AsyncClient) -> None:
    async def count(session) -> int:
        return len([item for item in ("a@example.com", "b@example.com") if await UserRepository(session).exists_by_email(item)])

    async def add(session, email: str) -> None:
        await AuthService(UserRepository(session), None, None).create_user_account(  # type: ignore[arg-type]
            email=email, password="long-password-1", display_name=None, preferred_locale=None
        )

    async with db.SessionLocal() as session:
        with pytest.raises(ZeroDivisionError):
            async with unit_of_work(session):
                await add(session, "a@example.com")
                raise ZeroDivisionError
        async with unit_of_work(session):
            await add(session, "b@example.com")
    async with db.SessionLocal() as session:
        assert await count(session) == 1
        assert await UserRepository(session).exists_by_email("b@example.com")


async def test_repository_update_saves_every_column(client: AsyncClient) -> None:
    profile = (await client.post("/api/profiles", json=PROFILE)).json()
    now = utcnow()
    plan = ApplicationPlanDto(
        id=new_uuid(), profile_id=profile["id"], user_id=None, pathway="direct_undergrad", entry_term="Fall 2028",
        major_slug="economics", target_school_ids=["mit"], cc_id=None, created_at=now, updated_at=now,
    )
    task = ApplicationPlanTaskDto(
        id=new_uuid(), plan_id=plan.id, school_id=None, template_key=None, title=LocalizedTextDto("a", "a"),
        description=LocalizedTextDto("a", "a"), status="todo", due_date=None, notes="", citation=None, sort_order=0,
        is_custom=False, estimated_hours=None, created_at=now, updated_at=now,
    )
    changed = replace(
        task, school_id="mit", template_key="essay", title=LocalizedTextDto("b", "c"),
        description=LocalizedTextDto("d", "e"), status="done", due_date=date(2028, 1, 2), notes="n",
        citation=CitationDto("s", "u", "c", "l", "t"), sort_order=3, is_custom=True, estimated_hours=1.5,
    )
    async with db.SessionLocal() as session:
        await ApplicationPlanRepository(session).insert(plan)
        tasks = ApplicationPlanTaskRepository(session)
        await tasks.insert(task)
        await tasks.update(changed)
        await session.commit()
    async with db.SessionLocal() as session:
        saved = await ApplicationPlanTaskRepository(session).find_by_id(task.id)
        assert saved is not None
        assert replace(saved, updated_at=now) == changed
        assert saved.updated_at > now


def test_rate_limit_error_tells_the_client_when_to_retry() -> None:
    error = CounselorRateLimitExceeded(30)
    assert (error.status_code, error.headers) == (429, {"Retry-After": "30"})


@pytest.mark.parametrize(("raw", "expected"), [('["a", 1, "b"]', ["a", "b"]), ("{}", []), ("oops", []), ("", []), (None, [])])
def test_unreadable_lists_count_as_empty(raw: str | None, expected: list[str]) -> None:
    assert parse_string_list(raw) == expected
