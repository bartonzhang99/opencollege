from sqlalchemy import select

from src.modules.transfer_tracker.dtos.plan import TransferPlanDto
from src.modules.transfer_tracker.mappers import plan as plan_mapper
from src.modules.transfer_tracker.models.transfer_plan import (
    TransferPlanRecord,
    TransferPlanRequirementRecord,
    TransferPlanSchoolRecord,
)
from src.shared.repository import EntityRepository
from src.shared.sql import lock_row


class TransferPlanRepository(EntityRepository[TransferPlanRecord, TransferPlanDto]):
    model = TransferPlanRecord

    def _to_dto(self, entity: TransferPlanRecord) -> TransferPlanDto:
        return plan_mapper.to_dto(entity)

    def _to_entity(self, dto: TransferPlanDto) -> TransferPlanRecord:
        return plan_mapper.to_entity(dto)

    async def update(self, dto: TransferPlanDto) -> TransferPlanDto:
        """Save the plan with its schools and requirements. Rows that did not change stay untouched."""
        # Parallel saves of one plan take turns. The later one must see the rows the earlier one added.
        await lock_row(self._session, TransferPlanRecord, dto.id)
        entity = (
            await self._session.execute(
                select(TransferPlanRecord)
                .where(TransferPlanRecord.id == dto.id)
                .execution_options(populate_existing=True)
            )
        ).scalar_one()
        wanted = plan_mapper.to_entity(dto)
        await self._save_schools(entity, list(wanted.schools))
        await self._save_requirements(entity, list(wanted.requirements))
        return await super().update(dto)

    async def assign_user(self, plan_id: str, user_id: str) -> TransferPlanDto:
        """Change the owner only. `update` would also rewrite the JSON columns and the child rows."""
        entity = await lock_row(self._session, TransferPlanRecord, plan_id)
        if entity is None:
            raise LookupError(f"Transfer plan {plan_id} does not exist")
        entity.user_id = user_id
        await self._session.flush()
        return self._to_dto(entity)

    async def _save_schools(self, entity: TransferPlanRecord, wanted: list[TransferPlanSchoolRecord]) -> None:
        saved = {row.school_id: row for row in entity.schools}
        kept = []
        for row in wanted:
            current = saved.pop(row.school_id, None)
            if current is not None:
                current.sort_order = row.sort_order
            kept.append(current or TransferPlanSchoolRecord(school_id=row.school_id, sort_order=row.sort_order))
        # History only sees rows that are deleted explicitly.
        for removed in saved.values():
            await self._session.delete(removed)
        entity.schools = kept

    async def _save_requirements(
        self, entity: TransferPlanRecord, wanted: list[TransferPlanRequirementRecord]
    ) -> None:
        saved = {(row.kind, row.requirement_key): row for row in entity.requirements}
        kept = []
        for row in wanted:
            current = saved.pop((row.kind, row.requirement_key), None)
            if current is not None:
                current.status, current.grade = row.status, row.grade
            kept.append(
                current
                or TransferPlanRequirementRecord(
                    kind=row.kind, requirement_key=row.requirement_key, status=row.status, grade=row.grade
                )
            )
        for removed in saved.values():
            await self._session.delete(removed)
        entity.requirements = kept

    async def find_by_profile_id(self, profile_id: str) -> TransferPlanDto | None:
        return await self._first(
            select(TransferPlanRecord).where(TransferPlanRecord.profile_id == profile_id)
        )

    async def find_by_user_id(self, user_id: str) -> TransferPlanDto | None:
        return await self._first(
            select(TransferPlanRecord)
            .where(TransferPlanRecord.user_id == user_id)
            .order_by(TransferPlanRecord.updated_at.desc())
        )
