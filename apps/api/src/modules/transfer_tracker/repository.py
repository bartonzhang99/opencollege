from sqlalchemy import select

from src.modules.transfer_tracker.dtos.plan import TransferPlanDto
from src.modules.transfer_tracker.mappers import plan as plan_mapper
from src.modules.transfer_tracker.models.transfer_plan import TransferPlanRecord
from src.shared.repository import EntityRepository


class TransferPlanRepository(EntityRepository[TransferPlanRecord, TransferPlanDto]):
    model = TransferPlanRecord

    def _to_dto(self, entity: TransferPlanRecord) -> TransferPlanDto:
        return plan_mapper.to_dto(entity)

    def _to_entity(self, dto: TransferPlanDto) -> TransferPlanRecord:
        return plan_mapper.to_entity(dto)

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
