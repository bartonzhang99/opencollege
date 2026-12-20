from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.orm import AnonymousCounselorUsage, utcnow


class AnonymousCounselorUsageRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, usage_id: str) -> AnonymousCounselorUsage | None:
        result = await self._session.execute(
            select(AnonymousCounselorUsage).where(AnonymousCounselorUsage.id == usage_id)
        )
        return result.scalar_one_or_none()

    async def increment(self, usage_id: str) -> AnonymousCounselorUsage:
        row = await self.get(usage_id)
        if row is None:
            row = AnonymousCounselorUsage(id=usage_id, queries_used=1, updated_at=utcnow())
            self._session.add(row)
        else:
            row.queries_used += 1
            row.updated_at = utcnow()
        await self._session.flush()
        return row
