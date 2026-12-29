from sqlalchemy import delete, select

from src.modules.application_plan.dtos.plan import ApplicationPlanDto, ApplicationPlanTaskDto
from src.modules.application_plan.mappers import plan as plan_mapper
from src.modules.application_plan.models.plan import ApplicationPlanRecord, ApplicationPlanTaskRecord
from src.shared.repository import EntityRepository


class ApplicationPlanRepository(EntityRepository[ApplicationPlanRecord, ApplicationPlanDto]):
    model = ApplicationPlanRecord

    def _to_dto(self, entity: ApplicationPlanRecord) -> ApplicationPlanDto:
        return plan_mapper.to_dto(entity)

    def _to_entity(self, dto: ApplicationPlanDto) -> ApplicationPlanRecord:
        return plan_mapper.to_entity(dto)

    async def find_by_profile_id(self, profile_id: str) -> ApplicationPlanDto | None:
        return await self._first(
            select(ApplicationPlanRecord).where(ApplicationPlanRecord.profile_id == profile_id)
        )

    async def find_by_user_id(self, user_id: str) -> ApplicationPlanDto | None:
        return await self._first(
            select(ApplicationPlanRecord)
            .where(ApplicationPlanRecord.user_id == user_id)
            .order_by(ApplicationPlanRecord.updated_at.desc())
        )


class ApplicationPlanTaskRepository(EntityRepository[ApplicationPlanTaskRecord, ApplicationPlanTaskDto]):
    model = ApplicationPlanTaskRecord

    def _to_dto(self, entity: ApplicationPlanTaskRecord) -> ApplicationPlanTaskDto:
        return plan_mapper.task_to_dto(entity)

    def _to_entity(self, dto: ApplicationPlanTaskDto) -> ApplicationPlanTaskRecord:
        return plan_mapper.task_to_entity(dto)

    async def list_by_plan_id(self, plan_id: str) -> list[ApplicationPlanTaskDto]:
        return await self._list(
            select(ApplicationPlanTaskRecord)
            .where(ApplicationPlanTaskRecord.plan_id == plan_id)
            .order_by(
                ApplicationPlanTaskRecord.due_date.asc().nulls_last(),
                ApplicationPlanTaskRecord.sort_order.asc(),
            )
        )

    async def delete_by_id(self, task_id: str) -> None:
        await self._session.execute(
            delete(ApplicationPlanTaskRecord).where(ApplicationPlanTaskRecord.id == task_id)
        )
        await self._session.flush()

    async def delete_generated_by_plan_id(self, plan_id: str) -> None:
        await self._session.execute(
            delete(ApplicationPlanTaskRecord).where(
                ApplicationPlanTaskRecord.plan_id == plan_id,
                ApplicationPlanTaskRecord.is_custom.is_(False),
            )
        )
        await self._session.flush()
