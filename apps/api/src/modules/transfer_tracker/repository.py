from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.ids import utcnow
from src.modules.transfer_tracker.dtos.plan import TransferPlanDto
from src.modules.transfer_tracker.mappers import plan as plan_mapper
from src.modules.transfer_tracker.models.transfer_plan import TransferPlanRecord


class TransferPlanRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_by_id(self, plan_id: str) -> TransferPlanDto | None:
        result = await self._session.execute(
            select(TransferPlanRecord).where(TransferPlanRecord.id == plan_id)
        )
        entity = result.scalar_one_or_none()
        return plan_mapper.to_dto(entity) if entity is not None else None

    async def find_by_profile_id(self, profile_id: str) -> TransferPlanDto | None:
        result = await self._session.execute(
            select(TransferPlanRecord).where(TransferPlanRecord.profile_id == profile_id)
        )
        entity = result.scalar_one_or_none()
        return plan_mapper.to_dto(entity) if entity is not None else None

    async def find_by_user_id(self, user_id: str) -> TransferPlanDto | None:
        result = await self._session.execute(
            select(TransferPlanRecord)
            .where(TransferPlanRecord.user_id == user_id)
            .order_by(TransferPlanRecord.updated_at.desc())
        )
        entity = result.scalars().first()
        return plan_mapper.to_dto(entity) if entity is not None else None

    async def insert(self, plan: TransferPlanDto) -> TransferPlanDto:
        entity = plan_mapper.to_entity(plan)
        self._session.add(entity)
        await self._session.flush()
        return plan_mapper.to_dto(entity)

    async def update(self, plan: TransferPlanDto) -> TransferPlanDto:
        result = await self._session.execute(
            select(TransferPlanRecord).where(TransferPlanRecord.id == plan.id)
        )
        entity = result.scalar_one()
        entity.profile_id = plan.profile_id
        entity.user_id = plan.user_id
        entity.cc_id = plan.cc_id
        entity.major_slug = plan.major_slug
        mapped = plan_mapper.to_entity(plan)
        entity.target_school_ids_json = mapped.target_school_ids_json
        entity.current_gpa = plan.current_gpa
        entity.completed_transferable_units = plan.completed_transferable_units
        entity.english_completed_count = plan.english_completed_count
        entity.math_completed = plan.math_completed
        entity.course_statuses_json = mapped.course_statuses_json
        entity.cal_getc_statuses_json = mapped.cal_getc_statuses_json
        entity.updated_at = utcnow()
        await self._session.flush()
        return plan_mapper.to_dto(entity)
