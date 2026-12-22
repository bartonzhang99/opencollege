from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.ids import utcnow
from src.modules.portfolios.dtos.portfolio import PortfolioDto, PortfolioSchoolDto, PortfolioStepDto
from src.modules.portfolios.mappers import portfolio as portfolio_mapper
from src.modules.portfolios.models.portfolio import (
    PortfolioActivityDayRecord,
    PortfolioSchoolRecord,
    PortfolioStepRecord,
    SchoolPortfolioRecord,
)


class PortfolioRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_profile_id(self, profile_id: str) -> list[PortfolioDto]:
        result = await self._session.execute(
            select(SchoolPortfolioRecord)
            .where(SchoolPortfolioRecord.profile_id == profile_id)
            .order_by(SchoolPortfolioRecord.sort_order.asc(), SchoolPortfolioRecord.created_at.asc())
        )
        return [portfolio_mapper.portfolio_to_dto(item) for item in result.scalars().all()]

    async def list_by_user_id(self, user_id: str) -> list[PortfolioDto]:
        result = await self._session.execute(
            select(SchoolPortfolioRecord)
            .where(SchoolPortfolioRecord.user_id == user_id)
            .order_by(SchoolPortfolioRecord.sort_order.asc(), SchoolPortfolioRecord.created_at.asc())
        )
        return [portfolio_mapper.portfolio_to_dto(item) for item in result.scalars().all()]

    async def find_by_id(self, portfolio_id: str) -> PortfolioDto | None:
        result = await self._session.execute(
            select(SchoolPortfolioRecord).where(SchoolPortfolioRecord.id == portfolio_id)
        )
        entity = result.scalar_one_or_none()
        return portfolio_mapper.portfolio_to_dto(entity) if entity is not None else None

    async def insert(self, portfolio: PortfolioDto) -> PortfolioDto:
        entity = portfolio_mapper.portfolio_to_entity(portfolio)
        self._session.add(entity)
        await self._session.flush()
        return portfolio_mapper.portfolio_to_dto(entity)

    async def update(self, portfolio: PortfolioDto) -> PortfolioDto:
        result = await self._session.execute(
            select(SchoolPortfolioRecord).where(SchoolPortfolioRecord.id == portfolio.id)
        )
        entity = result.scalar_one()
        entity.profile_id = portfolio.profile_id
        entity.user_id = portfolio.user_id
        entity.name_en = portfolio.name.en
        entity.name_zh = portfolio.name.zh_hans
        entity.pathway = portfolio.pathway
        entity.entry_term = portfolio.entry_term
        entity.major_slug = portfolio.major_slug
        entity.cc_id = portfolio.cc_id
        entity.sort_order = portfolio.sort_order
        entity.updated_at = utcnow()
        await self._session.flush()
        return portfolio_mapper.portfolio_to_dto(entity)

    async def delete_by_id(self, portfolio_id: str) -> None:
        await self._session.execute(
            delete(PortfolioStepRecord).where(PortfolioStepRecord.portfolio_id == portfolio_id)
        )
        await self._session.execute(
            delete(PortfolioSchoolRecord).where(PortfolioSchoolRecord.portfolio_id == portfolio_id)
        )
        await self._session.execute(
            delete(SchoolPortfolioRecord).where(SchoolPortfolioRecord.id == portfolio_id)
        )
        await self._session.flush()


class PortfolioSchoolRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_portfolio_ids(self, portfolio_ids: list[str]) -> list[PortfolioSchoolDto]:
        if not portfolio_ids:
            return []
        result = await self._session.execute(
            select(PortfolioSchoolRecord)
            .where(PortfolioSchoolRecord.portfolio_id.in_(portfolio_ids))
            .order_by(PortfolioSchoolRecord.sort_order.asc())
        )
        return [portfolio_mapper.school_to_dto(item) for item in result.scalars().all()]

    async def insert(self, school: PortfolioSchoolDto) -> PortfolioSchoolDto:
        entity = portfolio_mapper.school_to_entity(school)
        self._session.add(entity)
        await self._session.flush()
        return portfolio_mapper.school_to_dto(entity)

    async def insert_many(self, schools: list[PortfolioSchoolDto]) -> list[PortfolioSchoolDto]:
        entities = [portfolio_mapper.school_to_entity(item) for item in schools]
        self._session.add_all(entities)
        await self._session.flush()
        return [portfolio_mapper.school_to_dto(item) for item in entities]

    async def delete_school(self, portfolio_id: str, school_id: str) -> None:
        await self._session.execute(
            delete(PortfolioSchoolRecord).where(
                PortfolioSchoolRecord.portfolio_id == portfolio_id,
                PortfolioSchoolRecord.school_id == school_id,
            )
        )
        await self._session.flush()


class PortfolioStepRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_portfolio_ids(self, portfolio_ids: list[str]) -> list[PortfolioStepDto]:
        if not portfolio_ids:
            return []
        result = await self._session.execute(
            select(PortfolioStepRecord)
            .where(PortfolioStepRecord.portfolio_id.in_(portfolio_ids))
            .order_by(PortfolioStepRecord.sort_order.asc())
        )
        return [portfolio_mapper.step_to_dto(item) for item in result.scalars().all()]

    async def find_by_id(self, step_id: str) -> PortfolioStepDto | None:
        result = await self._session.execute(
            select(PortfolioStepRecord).where(PortfolioStepRecord.id == step_id)
        )
        entity = result.scalar_one_or_none()
        return portfolio_mapper.step_to_dto(entity) if entity is not None else None

    async def insert_many(self, steps: list[PortfolioStepDto]) -> list[PortfolioStepDto]:
        entities = [portfolio_mapper.step_to_entity(item) for item in steps]
        self._session.add_all(entities)
        await self._session.flush()
        return [portfolio_mapper.step_to_dto(item) for item in entities]

    async def insert(self, step: PortfolioStepDto) -> PortfolioStepDto:
        entity = portfolio_mapper.step_to_entity(step)
        self._session.add(entity)
        await self._session.flush()
        return portfolio_mapper.step_to_dto(entity)

    async def update(self, step: PortfolioStepDto) -> PortfolioStepDto:
        result = await self._session.execute(
            select(PortfolioStepRecord).where(PortfolioStepRecord.id == step.id)
        )
        entity = result.scalar_one()
        entity.school_id = step.school_id
        entity.template_key = step.template_key
        entity.stage = step.stage
        entity.scope = step.scope
        entity.title_en = step.title.en
        entity.title_zh = step.title.zh_hans
        entity.tip_en = step.tip.en
        entity.tip_zh = step.tip.zh_hans
        entity.status = step.status
        entity.due_date = step.due_date
        entity.minutes = step.minutes
        entity.sort_order = step.sort_order
        entity.is_custom = step.is_custom
        entity.source_label = step.source_label
        entity.source_url = step.source_url
        entity.updated_at = utcnow()
        await self._session.flush()
        return portfolio_mapper.step_to_dto(entity)

    async def delete_by_id(self, step_id: str) -> None:
        await self._session.execute(delete(PortfolioStepRecord).where(PortfolioStepRecord.id == step_id))
        await self._session.flush()

    async def delete_for_school(self, portfolio_id: str, school_id: str) -> None:
        await self._session.execute(
            delete(PortfolioStepRecord).where(
                PortfolioStepRecord.portfolio_id == portfolio_id,
                PortfolioStepRecord.school_id == school_id,
            )
        )
        await self._session.flush()


class PortfolioActivityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_dates(self, profile_id: str) -> list[date]:
        result = await self._session.execute(
            select(PortfolioActivityDayRecord)
            .where(PortfolioActivityDayRecord.profile_id == profile_id)
            .order_by(PortfolioActivityDayRecord.activity_date.asc())
        )
        return [portfolio_mapper.activity_date(item) for item in result.scalars().all()]

    async def record_day(self, profile_id: str, activity_date: date) -> None:
        result = await self._session.execute(
            select(PortfolioActivityDayRecord).where(
                PortfolioActivityDayRecord.profile_id == profile_id,
                PortfolioActivityDayRecord.activity_date == activity_date,
            )
        )
        if result.scalar_one_or_none() is not None:
            return
        self._session.add(
            PortfolioActivityDayRecord(
                profile_id=profile_id,
                activity_date=activity_date,
            )
        )
        await self._session.flush()
