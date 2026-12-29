from dataclasses import replace
from datetime import date, datetime

import pytest
from httpx import AsyncClient
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession

import src.api.deps  # noqa: F401  (loads every repository)
from src import db
from src.models.ids import new_uuid, utcnow
from src.modules.application_plan.dtos.plan import ApplicationPlanDto, ApplicationPlanTaskDto
from src.modules.application_plan.repository import ApplicationPlanRepository, ApplicationPlanTaskRepository
from src.modules.auth.dtos.user import UserDto
from src.modules.auth.repository import UserRepository
from src.modules.auth.service import AuthService
from src.services.rate_limit import CounselorRateLimitExceeded
from src.shared.citation import CitationDto
from src.shared.entity import AppendOnlyEntity, BaseEntity, UtcDateTime
from src.shared.localized import LocalizedTextDto
from src.shared.parsing import parse_string_list
from src.shared.repository import BASE_COLUMNS, EntityRepository
from src.shared.unit_of_work import unit_of_work
from tests.test_concurrency import PROFILE


async def _add_user(session: AsyncSession, email: str) -> UserDto:
    return await AuthService(UserRepository(session), None, None).create_user_account(  # type: ignore[arg-type]
        email=email, password="long-password-1", display_name=None, preferred_locale=None
    )


async def test_unit_of_work_commits_or_rolls_back_everything(client: AsyncClient) -> None:
    async with db.SessionLocal() as session:
        with pytest.raises(ZeroDivisionError):
            async with unit_of_work(session):
                await _add_user(session, "a@example.com")
                raise ZeroDivisionError
        async with unit_of_work(session):
            await _add_user(session, "b@example.com")
    async with db.SessionLocal() as session:
        assert not await UserRepository(session).exists_by_email("a@example.com")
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


@pytest.mark.parametrize(
    ("method", "url", "body", "status", "detail"),
    [
        ("GET", "/api/auth/me", None, 401, "Authentication required"),
        ("GET", "/api/profiles/missing", None, 404, "Profile not found"),
        ("GET", "/api/portfolios/missing", None, 404, "Portfolio not found"),
        ("PATCH", "/api/plan/tasks/missing", {"status": "done"}, 404, "Application plan not found"),
        ("GET", "/api/transfer-tracker/plan?major=missing", None, 400, "Unknown major"),
        ("GET", "/api/v1/data-platform/institutions/missing/provenance", None, 404, "Institution provenance not found"),
    ],
)
async def test_each_feature_reports_its_errors(
    client: AsyncClient, method: str, url: str, body: dict[str, str] | None, status: int, detail: str
) -> None:
    response = await client.request(method, url, json=body)
    assert (response.status_code, response.json()) == (status, {"detail": detail})


def test_rate_limit_error_tells_the_client_when_to_retry() -> None:
    error = CounselorRateLimitExceeded(30)
    assert (error.status_code, error.headers) == (429, {"Retry-After": "30"})


@pytest.mark.parametrize(("raw", "expected"), [('["a", 1, "b"]', ["a", "b"]), ("{}", []), ("oops", []), ("", []), (None, [])])
def test_unreadable_lists_count_as_empty(raw: str | None, expected: list[str]) -> None:
    assert parse_string_list(raw) == expected


def _filled(model: type[AppendOnlyEntity]) -> AppendOnlyEntity:
    """Build a row with a value in every column, including the ones that may be empty."""
    values: dict[type, object] = {str: "1", int: 7, float: 7.5, bool: True, date: date(2028, 1, 2), datetime: utcnow()}
    types = {column.key: column.columns[0].type for column in inspect(model).column_attrs}
    return model(
        **{key: values[datetime if isinstance(kind, UtcDateTime) else kind.python_type] for key, kind in types.items()}
    )


@pytest.mark.parametrize("repository", EntityRepository.__subclasses__(), ids=lambda repository: repository.__name__)
def test_repository_mappers_keep_every_column(repository: type[EntityRepository]) -> None:
    """`update` writes every column, so a mapper that forgets one would erase it."""
    mapped = repository(None)  # type: ignore[arg-type]
    dto_source = _filled(repository.model)
    dto = mapped._to_dto(dto_source)
    entity = mapped._to_entity(dto)
    filled = set(inspect(entity).dict)
    columns = {column.key for column in inspect(repository.model).column_attrs}
    assert columns - BASE_COLUMNS <= filled
    assert repository.never_updated <= columns
    # Mappers may leave the timestamps to the base entity.
    entity.created_at = dto_source.created_at
    if isinstance(entity, BaseEntity) and isinstance(dto_source, BaseEntity):
        entity.updated_at = dto_source.updated_at
    assert mapped._to_dto(entity) == dto


async def test_update_does_not_touch_the_counselor_counter(client: AsyncClient) -> None:
    async with db.SessionLocal() as session:
        user = await _add_user(session, "a@example.com")
        await session.commit()
    async with db.SessionLocal() as session:
        assert await UserRepository(session).increment_counselor_queries_below_limit(user.id, 3)
        await session.commit()
    async with db.SessionLocal() as session:
        saved = await UserRepository(session).update(replace(user, display_name="New name"))
        assert (saved.display_name, saved.counselor_queries_used) == ("New name", 1)
