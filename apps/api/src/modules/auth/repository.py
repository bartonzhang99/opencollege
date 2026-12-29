from datetime import datetime

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from src.models.ids import utcnow
from src.modules.auth.dtos.email_code import EmailCodeDto, EmailCodePurpose
from src.modules.auth.dtos.refresh_token import RefreshTokenDto
from src.modules.auth.dtos.user import UserDto
from src.modules.auth.errors import DuplicateEmailError
from src.modules.auth.mappers import email_code as email_code_mapper
from src.modules.auth.mappers import refresh_token as refresh_token_mapper
from src.modules.auth.mappers import user as user_mapper
from src.modules.auth.models.email_code import EmailCode
from src.modules.auth.models.refresh_token import RefreshToken
from src.modules.auth.models.user import User
from src.shared.history import SKIP_HISTORY
from src.shared.repository import EntityRepository
from src.shared.sql import lock_row


class UserRepository(EntityRepository[User, UserDto]):
    model = User
    never_updated = frozenset({"counselor_queries_used"})

    def _to_dto(self, entity: User) -> UserDto:
        return user_mapper.to_dto(entity)

    def _to_entity(self, dto: UserDto) -> User:
        return user_mapper.to_entity(dto)

    async def find_by_email(self, email: str) -> UserDto | None:
        return await self._first(select(User).where(User.email == email))

    async def find_by_google_sub(self, google_sub: str) -> UserDto | None:
        return await self._first(select(User).where(User.google_sub == google_sub))

    async def exists_by_email(self, email: str) -> bool:
        result = await self._session.execute(select(User.id).where(User.email == email))
        return result.scalar_one_or_none() is not None

    async def insert(self, dto: UserDto) -> UserDto:
        try:
            return await super().insert(dto)
        except IntegrityError as exc:
            raise DuplicateEmailError() from exc

    async def lock_by_id(self, user_id: str) -> UserDto | None:
        """Read the account as it is now, and hold it until the transaction ends."""
        entity = await lock_row(self._session, User, user_id)
        return self._to_dto(entity) if entity is not None else None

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


class RefreshTokenRepository(EntityRepository[RefreshToken, RefreshTokenDto]):
    model = RefreshToken

    def _to_dto(self, entity: RefreshToken) -> RefreshTokenDto:
        return refresh_token_mapper.to_dto(entity)

    def _to_entity(self, dto: RefreshTokenDto) -> RefreshToken:
        return refresh_token_mapper.to_entity(dto)

    async def find_by_token_hash(self, token_hash: str) -> RefreshTokenDto | None:
        return await self._first(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )

    async def revoke_if_active(self, token_id: str) -> bool:
        """Use up one token in a single statement. Return False if another request was first."""
        result = await self._session.execute(
            update(RefreshToken)
            .where(RefreshToken.id == token_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=utcnow())
            .returning(RefreshToken.id)
            .execution_options(synchronize_session=False)
        )
        return result.scalar_one_or_none() is not None

    async def revoke_all_for_user(self, user_id: str) -> None:
        await self._session.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=utcnow())
            .execution_options(synchronize_session=False)
        )


class EmailCodeRepository(EntityRepository[EmailCode, EmailCodeDto]):
    model = EmailCode

    def _to_dto(self, entity: EmailCode) -> EmailCodeDto:
        return email_code_mapper.to_dto(entity)

    def _to_entity(self, dto: EmailCodeDto) -> EmailCode:
        return email_code_mapper.to_entity(dto)

    async def list_newest_first(self, user_id: str, purpose: EmailCodePurpose) -> list[EmailCodeDto]:
        return await self._list(
            select(EmailCode)
            .where(EmailCode.user_id == user_id, EmailCode.purpose == purpose)
            .order_by(EmailCode.created_at.desc())
        )

    async def delete_older_than(self, user_id: str, cutoff: datetime) -> None:
        await self._session.execute(
            delete(EmailCode)
            .where(EmailCode.user_id == user_id, EmailCode.created_at < cutoff)
            .execution_options(synchronize_session=False)
        )
