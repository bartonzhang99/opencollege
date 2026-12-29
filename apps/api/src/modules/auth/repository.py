from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.orm import utcnow
from src.modules.auth.dtos.refresh_token import RefreshTokenDto
from src.modules.auth.dtos.user import UserDto
from src.modules.auth.errors import DuplicateEmailError
from src.modules.auth.mappers import refresh_token as refresh_token_mapper
from src.modules.auth.mappers import user as user_mapper
from src.modules.auth.models.refresh_token import RefreshToken
from src.modules.auth.models.user import User
from src.shared.history import SKIP_HISTORY


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_by_id(self, user_id: str) -> UserDto | None:
        result = await self._session.execute(select(User).where(User.id == user_id))
        entity = result.scalar_one_or_none()
        return user_mapper.to_dto(entity) if entity is not None else None

    async def find_by_email(self, email: str) -> UserDto | None:
        result = await self._session.execute(select(User).where(User.email == email))
        entity = result.scalar_one_or_none()
        return user_mapper.to_dto(entity) if entity is not None else None

    async def find_by_google_sub(self, google_sub: str) -> UserDto | None:
        result = await self._session.execute(select(User).where(User.google_sub == google_sub))
        entity = result.scalar_one_or_none()
        return user_mapper.to_dto(entity) if entity is not None else None

    async def exists_by_email(self, email: str) -> bool:
        result = await self._session.execute(select(User.id).where(User.email == email))
        return result.scalar_one_or_none() is not None

    async def insert(self, user: UserDto) -> UserDto:
        entity = user_mapper.to_entity(user)
        self._session.add(entity)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            raise DuplicateEmailError() from exc
        return user_mapper.to_dto(entity)

    async def update(self, user: UserDto) -> UserDto:
        result = await self._session.execute(select(User).where(User.id == user.id))
        entity = result.scalar_one()
        entity.email = user.email
        entity.password_hash = user.password_hash
        entity.google_sub = user.google_sub
        entity.display_name = user.display_name
        entity.preferred_locale = user.preferred_locale
        entity.plan_tier = user.plan_tier
        entity.counselor_queries_used = user.counselor_queries_used
        entity.is_active = user.is_active
        await self._session.flush()
        return user_mapper.to_dto(entity)

    async def increment_counselor_queries_below_limit(self, user_id: str, limit: int) -> bool:
        """Count one query in a single statement. Return False once the limit is reached."""
        result = await self._session.execute(
            update(User)
            .where(User.id == user_id, User.counselor_queries_used < limit)
            .values(counselor_queries_used=User.counselor_queries_used + 1, updated_at=utcnow())
            .returning(User.id)
            .execution_options(synchronize_session=False, **SKIP_HISTORY)
        )
        return result.scalar_one_or_none() is not None


class RefreshTokenRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_by_id(self, token_id: str) -> RefreshTokenDto | None:
        result = await self._session.execute(select(RefreshToken).where(RefreshToken.id == token_id))
        entity = result.scalar_one_or_none()
        return refresh_token_mapper.to_dto(entity) if entity is not None else None

    async def find_by_token_hash(self, token_hash: str) -> RefreshTokenDto | None:
        result = await self._session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        entity = result.scalar_one_or_none()
        return refresh_token_mapper.to_dto(entity) if entity is not None else None

    async def insert(self, token: RefreshTokenDto) -> RefreshTokenDto:
        entity = refresh_token_mapper.to_entity(token)
        self._session.add(entity)
        await self._session.flush()
        return refresh_token_mapper.to_dto(entity)

    async def revoke_by_id(self, token_id: str, *, when: datetime | None = None) -> RefreshTokenDto | None:
        result = await self._session.execute(select(RefreshToken).where(RefreshToken.id == token_id))
        entity = result.scalar_one_or_none()
        if entity is None:
            return None
        entity.revoked_at = when or utcnow()
        await self._session.flush()
        return refresh_token_mapper.to_dto(entity)
