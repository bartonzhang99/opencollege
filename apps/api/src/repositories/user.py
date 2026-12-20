from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.orm import User, utcnow


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: str) -> User | None:
        result = await self._session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        result = await self._session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def add(self, user: User) -> User:
        self._session.add(user)
        await self._session.flush()
        return user

    async def increment_counselor_queries(self, user: User) -> User:
        user.counselor_queries_used += 1
        user.updated_at = utcnow()
        await self._session.flush()
        return user

    async def touch(self, user: User, *, when: datetime | None = None) -> User:
        user.updated_at = when or utcnow()
        await self._session.flush()
        return user
