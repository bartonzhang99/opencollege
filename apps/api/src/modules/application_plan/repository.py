from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.ids import utcnow
from src.modules.application_plan.dtos.plan import ApplicationPlanDto, ApplicationPlanTaskDto
from src.modules.application_plan.mappers import plan as plan_mapper
from src.modules.application_plan.models.plan import ApplicationPlanRecord, ApplicationPlanTaskRecord


class ApplicationPlanRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_by_id(self, plan_id: str) -> ApplicationPlanDto | None:
        result = await self._session.execute(
            select(ApplicationPlanRecord).where(ApplicationPlanRecord.id == plan_id)
        )
        entity = result.scalar_one_or_none()
        return plan_mapper.to_dto(entity) if entity is not None else None

    async def find_by_profile_id(self, profile_id: str) -> ApplicationPlanDto | None:
        result = await self._session.execute(
            select(ApplicationPlanRecord).where(ApplicationPlanRecord.profile_id == profile_id)
        )
        entity = result.scalar_one_or_none()
        return plan_mapper.to_dto(entity) if entity is not None else None

    async def find_by_user_id(self, user_id: str) -> ApplicationPlanDto | None:
        result = await self._session.execute(
            select(ApplicationPlanRecord)
            .where(ApplicationPlanRecord.user_id == user_id)
            .order_by(ApplicationPlanRecord.updated_at.desc())
        )
        entity = result.scalars().first()
        return plan_mapper.to_dto(entity) if entity is not None else None

    async def insert(self, plan: ApplicationPlanDto) -> ApplicationPlanDto:
        entity = plan_mapper.to_entity(plan)
        self._session.add(entity)
        await self._session.flush()
        return plan_mapper.to_dto(entity)

    async def update(self, plan: ApplicationPlanDto) -> ApplicationPlanDto:
        result = await self._session.execute(
            select(ApplicationPlanRecord).where(ApplicationPlanRecord.id == plan.id)
        )
        entity = result.scalar_one()
        mapped = plan_mapper.to_entity(plan)
        entity.profile_id = plan.profile_id
        entity.user_id = plan.user_id
        entity.pathway = plan.pathway
        entity.entry_term = plan.entry_term
        entity.major_slug = plan.major_slug
        entity.target_school_ids_json = mapped.target_school_ids_json
        entity.cc_id = plan.cc_id
        entity.updated_at = utcnow()
        await self._session.flush()
        return plan_mapper.to_dto(entity)


class ApplicationPlanTaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_by_id(self, task_id: str) -> ApplicationPlanTaskDto | None:
        result = await self._session.execute(
            select(ApplicationPlanTaskRecord).where(ApplicationPlanTaskRecord.id == task_id)
        )
        entity = result.scalar_one_or_none()
        return plan_mapper.task_to_dto(entity) if entity is not None else None

    async def list_by_plan_id(self, plan_id: str) -> list[ApplicationPlanTaskDto]:
        result = await self._session.execute(
            select(ApplicationPlanTaskRecord)
            .where(ApplicationPlanTaskRecord.plan_id == plan_id)
            .order_by(
                ApplicationPlanTaskRecord.due_date.asc().nulls_last(),
                ApplicationPlanTaskRecord.sort_order.asc(),
            )
        )
        return plan_mapper.tasks_to_dtos(list(result.scalars().all()))

    async def insert(self, task: ApplicationPlanTaskDto) -> ApplicationPlanTaskDto:
        entity = plan_mapper.task_to_entity(task)
        self._session.add(entity)
        await self._session.flush()
        return plan_mapper.task_to_dto(entity)

    async def insert_many(self, tasks: list[ApplicationPlanTaskDto]) -> list[ApplicationPlanTaskDto]:
        entities = [plan_mapper.task_to_entity(task) for task in tasks]
        self._session.add_all(entities)
        await self._session.flush()
        return plan_mapper.tasks_to_dtos(entities)

    async def update(self, task: ApplicationPlanTaskDto) -> ApplicationPlanTaskDto:
        result = await self._session.execute(
            select(ApplicationPlanTaskRecord).where(ApplicationPlanTaskRecord.id == task.id)
        )
        entity = result.scalar_one()
        mapped = plan_mapper.task_to_entity(task)
        entity.school_id = task.school_id
        entity.title_en = task.title.en
        entity.title_zh = task.title.zh_hans
        entity.description_en = task.description.en
        entity.description_zh = task.description.zh_hans
        entity.status = task.status
        entity.due_date = task.due_date
        entity.notes = task.notes
        entity.citation_json = mapped.citation_json
        entity.sort_order = task.sort_order
        entity.estimated_hours = task.estimated_hours
        entity.updated_at = utcnow()
        await self._session.flush()
        return plan_mapper.task_to_dto(entity)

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
