from sqlalchemy.ext.asyncio import AsyncSession

from src.models.ids import utcnow
from src.models.orm import AnonymousCounselorUsage
from src.shared.sql import upsert


class AnonymousCounselorUsageRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def increment_below_limit(self, usage_id: str, limit: int) -> bool:
        """Count one query in a single statement. Return False once the limit is reached."""
        result = await self._session.execute(
            upsert(self._session, AnonymousCounselorUsage)
            .values(id=usage_id, queries_used=1, updated_at=utcnow())
            .on_conflict_do_update(
                index_elements=[AnonymousCounselorUsage.id],
                set_={"queries_used": AnonymousCounselorUsage.queries_used + 1, "updated_at": utcnow()},
                where=AnonymousCounselorUsage.queries_used < limit,
            )
            .returning(AnonymousCounselorUsage.id)
        )
        return result.scalar_one_or_none() is not None
