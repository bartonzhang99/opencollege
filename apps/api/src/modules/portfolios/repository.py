from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.ids import new_uuid
from src.modules.portfolios.dtos.portfolio import PortfolioDto, PortfolioSchoolDto, PortfolioStepDto
from src.modules.portfolios.mappers import portfolio as portfolio_mapper
from src.modules.portfolios.models.portfolio import (
    PortfolioActivityDayRecord,
    PortfolioSchoolRecord,
    PortfolioStepRecord,
    SchoolPortfolioRecord,
)
from src.shared.history import delete_tracked
from src.shared.repository import EntityRepository
from src.shared.sql import upsert


class PortfolioRepository(EntityRepository[SchoolPortfolioRecord, PortfolioDto]):
    model = SchoolPortfolioRecord

    def _to_dto(self, entity: SchoolPortfolioRecord) -> PortfolioDto:
        return portfolio_mapper.portfolio_to_dto(entity)

    def _to_entity(self, dto: PortfolioDto) -> SchoolPortfolioRecord:
        return portfolio_mapper.portfolio_to_entity(dto)

    async def list_by_profile_id(self, profile_id: str) -> list[PortfolioDto]:
        return await self._list(
            select(SchoolPortfolioRecord)
            .where(SchoolPortfolioRecord.profile_id == profile_id)
            .order_by(SchoolPortfolioRecord.sort_order.asc(), SchoolPortfolioRecord.created_at.asc())
        )

    async def list_by_user_id(self, user_id: str) -> list[PortfolioDto]:
        return await self._list(
            select(SchoolPortfolioRecord)
            .where(SchoolPortfolioRecord.user_id == user_id)
            .order_by(SchoolPortfolioRecord.sort_order.asc(), SchoolPortfolioRecord.created_at.asc())
        )

    async def delete_by_id(self, portfolio_id: str) -> None:
        # The portfolio goes last: its steps and schools find their owner through it.
        await delete_tracked(
            self._session, PortfolioStepRecord, PortfolioStepRecord.portfolio_id == portfolio_id
        )
        await delete_tracked(
            self._session, PortfolioSchoolRecord, PortfolioSchoolRecord.portfolio_id == portfolio_id
        )
        await delete_tracked(self._session, SchoolPortfolioRecord, SchoolPortfolioRecord.id == portfolio_id)


class PortfolioSchoolRepository(EntityRepository[PortfolioSchoolRecord, PortfolioSchoolDto]):
    model = PortfolioSchoolRecord

    def _to_dto(self, entity: PortfolioSchoolRecord) -> PortfolioSchoolDto:
        return portfolio_mapper.school_to_dto(entity)

    def _to_entity(self, dto: PortfolioSchoolDto) -> PortfolioSchoolRecord:
        return portfolio_mapper.school_to_entity(dto)

    async def list_by_portfolio_ids(self, portfolio_ids: list[str]) -> list[PortfolioSchoolDto]:
        if not portfolio_ids:
            return []
        return await self._list(
            select(PortfolioSchoolRecord)
            .where(PortfolioSchoolRecord.portfolio_id.in_(portfolio_ids))
            .order_by(PortfolioSchoolRecord.sort_order.asc())
        )

    async def delete_school(self, portfolio_id: str, school_id: str) -> None:
        await delete_tracked(
            self._session,
            PortfolioSchoolRecord,
            PortfolioSchoolRecord.portfolio_id == portfolio_id,
            PortfolioSchoolRecord.school_id == school_id,
        )


class PortfolioStepRepository(EntityRepository[PortfolioStepRecord, PortfolioStepDto]):
    model = PortfolioStepRecord

    def _to_dto(self, entity: PortfolioStepRecord) -> PortfolioStepDto:
        return portfolio_mapper.step_to_dto(entity)

    def _to_entity(self, dto: PortfolioStepDto) -> PortfolioStepRecord:
        return portfolio_mapper.step_to_entity(dto)

    async def list_by_portfolio_ids(self, portfolio_ids: list[str]) -> list[PortfolioStepDto]:
        if not portfolio_ids:
            return []
        return await self._list(
            select(PortfolioStepRecord)
            .where(PortfolioStepRecord.portfolio_id.in_(portfolio_ids))
            .order_by(PortfolioStepRecord.sort_order.asc())
        )

    async def delete_by_id(self, step_id: str) -> None:
        await delete_tracked(self._session, PortfolioStepRecord, PortfolioStepRecord.id == step_id)

    async def delete_for_school(self, portfolio_id: str, school_id: str) -> None:
        await delete_tracked(
            self._session,
            PortfolioStepRecord,
            PortfolioStepRecord.portfolio_id == portfolio_id,
            PortfolioStepRecord.school_id == school_id,
        )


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
        await self._session.execute(
            upsert(self._session, PortfolioActivityDayRecord)
            .values(id=new_uuid(), profile_id=profile_id, activity_date=activity_date)
            .on_conflict_do_nothing(index_elements=["profile_id", "activity_date"])
        )
