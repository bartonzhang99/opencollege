from dataclasses import replace

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.ids import new_uuid, utcnow
from src.modules.transfer_tracker.dtos.plan import CourseStatusDto, TransferPlanDto
from src.modules.transfer_tracker.mappers import plan as plan_mapper
from src.modules.transfer_tracker.models.transfer_plan import (
    TransferCalGetcProgressRecord,
    TransferCourseProgressRecord,
    TransferPlanRecord,
    TransferPlanSchoolRecord,
)


class TransferPlanRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_by_id(self, plan_id: str) -> TransferPlanDto | None:
        result = await self._session.execute(
            select(TransferPlanRecord).where(TransferPlanRecord.id == plan_id)
        )
        entity = result.scalar_one_or_none()
        return await self._to_dto(entity) if entity is not None else None

    async def find_by_profile_id(self, profile_id: str) -> TransferPlanDto | None:
        result = await self._session.execute(
            select(TransferPlanRecord).where(TransferPlanRecord.profile_id == profile_id)
        )
        entity = result.scalar_one_or_none()
        return await self._to_dto(entity) if entity is not None else None

    async def find_by_user_id(self, user_id: str) -> TransferPlanDto | None:
        result = await self._session.execute(
            select(TransferPlanRecord)
            .where(TransferPlanRecord.user_id == user_id)
            .order_by(TransferPlanRecord.updated_at.desc())
        )
        entity = result.scalars().first()
        return await self._to_dto(entity) if entity is not None else None

    async def insert(self, plan: TransferPlanDto) -> TransferPlanDto:
        entity = plan_mapper.to_entity(plan)
        self._session.add(entity)
        await self._session.flush()
        saved = await self._replace_children(plan)
        return plan_mapper.to_dto(
            entity,
            target_school_ids=saved.target_school_ids,
            course_statuses=saved.course_statuses,
            cal_getc_statuses=saved.cal_getc_statuses,
        )

    async def update(self, plan: TransferPlanDto) -> TransferPlanDto:
        result = await self._session.execute(
            select(TransferPlanRecord).where(TransferPlanRecord.id == plan.id)
        )
        entity = result.scalar_one()
        entity.profile_id = plan.profile_id
        entity.user_id = plan.user_id
        entity.cc_id = plan.cc_id
        entity.major_slug = plan.major_slug
        entity.current_gpa = plan.current_gpa
        entity.completed_transferable_units = plan.completed_transferable_units
        entity.english_completed_count = plan.english_completed_count
        entity.math_completed = plan.math_completed
        entity.updated_at = utcnow()
        saved = await self._replace_children(plan)
        await self._session.flush()
        return plan_mapper.to_dto(
            entity,
            target_school_ids=saved.target_school_ids,
            course_statuses=saved.course_statuses,
            cal_getc_statuses=saved.cal_getc_statuses,
        )

    async def _to_dto(self, entity: TransferPlanRecord) -> TransferPlanDto:
        return plan_mapper.to_dto(
            entity,
            target_school_ids=await self._school_ids(entity.id),
            course_statuses=await self._course_statuses(entity.id),
            cal_getc_statuses=await self._cal_getc_statuses(entity.id),
        )

    async def _school_ids(self, plan_id: str) -> list[str]:
        result = await self._session.execute(
            select(TransferPlanSchoolRecord)
            .where(TransferPlanSchoolRecord.plan_id == plan_id)
            .order_by(TransferPlanSchoolRecord.sort_order.asc(), TransferPlanSchoolRecord.school_id.asc())
        )
        return [row.school_id for row in result.scalars().all()]

    async def _course_statuses(self, plan_id: str) -> dict[str, CourseStatusDto]:
        result = await self._session.execute(
            select(TransferCourseProgressRecord).where(TransferCourseProgressRecord.plan_id == plan_id)
        )
        return plan_mapper.course_progress_to_dtos(list(result.scalars().all()))

    async def _cal_getc_statuses(self, plan_id: str) -> dict[str, CourseStatusDto]:
        result = await self._session.execute(
            select(TransferCalGetcProgressRecord).where(TransferCalGetcProgressRecord.plan_id == plan_id)
        )
        return plan_mapper.cal_getc_progress_to_dtos(list(result.scalars().all()))

    async def _replace_children(self, plan: TransferPlanDto) -> TransferPlanDto:
        await self._session.execute(
            delete(TransferPlanSchoolRecord).where(TransferPlanSchoolRecord.plan_id == plan.id)
        )
        await self._session.execute(
            delete(TransferCourseProgressRecord).where(TransferCourseProgressRecord.plan_id == plan.id)
        )
        await self._session.execute(
            delete(TransferCalGetcProgressRecord).where(TransferCalGetcProgressRecord.plan_id == plan.id)
        )
        unique_schools = list(dict.fromkeys(plan.target_school_ids))
        self._session.add_all(
            [
                TransferPlanSchoolRecord(
                    id=new_uuid(),
                    plan_id=plan.id,
                    school_id=school_id,
                    sort_order=index,
                )
                for index, school_id in enumerate(unique_schools)
            ]
        )
        self._session.add_all(
            [
                TransferCourseProgressRecord(
                    id=new_uuid(),
                    plan_id=plan.id,
                    requirement_id=requirement_id,
                    status=status.status,
                    grade=status.grade,
                )
                for requirement_id, status in plan.course_statuses.items()
            ]
        )
        self._session.add_all(
            [
                TransferCalGetcProgressRecord(
                    id=new_uuid(),
                    plan_id=plan.id,
                    area_id=area_id,
                    status=status.status,
                    grade=status.grade,
                )
                for area_id, status in plan.cal_getc_statuses.items()
            ]
        )
        await self._session.flush()
        return replace(plan, target_school_ids=unique_schools)
