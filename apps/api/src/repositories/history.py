from datetime import datetime

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import Base
from src.shared.history import HistoryEntity


class HistoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def delete_older_than(self, cutoff: datetime) -> None:
        for mapper in Base.registry.mappers:
            if issubclass(mapper.class_, HistoryEntity):
                await self._session.execute(delete(mapper.class_).where(mapper.class_.created_at < cutoff))
