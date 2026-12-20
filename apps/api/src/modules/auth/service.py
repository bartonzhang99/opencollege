from dataclasses import replace
from datetime import UTC, datetime

from src.models.orm import new_uuid, utcnow
from src.modules.auth.dtos.refresh_token import RefreshTokenDto
from src.modules.auth.dtos.session import TokenPairDto
from src.modules.auth.dtos.user import PreferredLocale, UserDto
from src.modules.auth.errors import AuthError, DuplicateEmailError
from src.modules.auth.passwords import hash_password, normalize_email, verify_password
from src.modules.auth.repository import RefreshTokenRepository, UserRepository
from src.modules.auth.tokens import (
    create_access_token,
    create_refresh_token_value,
    hash_refresh_token,
    refresh_expiry,
)


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        refresh_tokens: RefreshTokenRepository,
    ) -> None:
        self._users = users
        self._refresh_tokens = refresh_tokens

    async def create_user_account(
        self,
        *,
        email: str,
        password: str,
        display_name: str | None,
        preferred_locale: PreferredLocale | None,
    ) -> UserDto:
        normalized = normalize_email(email)
        if await self._users.exists_by_email(normalized):
            raise DuplicateEmailError()
        now = utcnow()
        user = UserDto(
            id=new_uuid(),
            email=normalized,
            password_hash=hash_password(password),
            display_name=display_name.strip() if display_name and display_name.strip() else None,
            preferred_locale=preferred_locale or "en",
            plan_tier="free",
            counselor_queries_used=0,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        return await self._users.insert(user)

    async def verify_user_credentials(self, *, email: str, password: str) -> UserDto:
        user = await self._users.find_by_email(normalize_email(email))
        password_ok = verify_password(password, user.password_hash if user is not None else None)
        if user is None or not password_ok or not user.is_active:
            raise AuthError(401, "Invalid email or password")
        return user

    async def get_active_user(self, user_id: str) -> UserDto:
        user = await self._users.find_by_id(user_id)
        if user is None or not user.is_active:
            raise AuthError(401, "Invalid or expired token")
        return user

    async def issue_token_pair(self, user: UserDto) -> TokenPairDto:
        refresh_value = create_refresh_token_value()
        await self._refresh_tokens.insert(
            RefreshTokenDto(
                id=new_uuid(),
                user_id=user.id,
                token_hash=hash_refresh_token(refresh_value),
                expires_at=refresh_expiry(),
                revoked_at=None,
                created_at=utcnow(),
            )
        )
        return TokenPairDto(
            user=user,
            access_token=create_access_token(user.id),
            refresh_token=refresh_value,
        )

    async def rotate_refresh_token(self, refresh_token: str) -> TokenPairDto:
        stored = await self._require_active_refresh_token(refresh_token)
        user = await self._users.find_by_id(stored.user_id)
        if user is None or not user.is_active:
            raise AuthError(401, "Invalid refresh token")
        await self._refresh_tokens.revoke_by_id(stored.id)
        return await self.issue_token_pair(user)

    async def revoke_refresh_token(self, refresh_token: str) -> None:
        stored = await self._refresh_tokens.find_by_token_hash(hash_refresh_token(refresh_token))
        if stored is not None and stored.revoked_at is None:
            await self._refresh_tokens.revoke_by_id(stored.id)

    async def consume_counselor_quota(self, user: UserDto) -> UserDto:
        updated = replace(
            user,
            counselor_queries_used=user.counselor_queries_used + 1,
            updated_at=utcnow(),
        )
        return await self._users.update(updated)

    async def _require_active_refresh_token(self, refresh_token: str) -> RefreshTokenDto:
        stored = await self._refresh_tokens.find_by_token_hash(hash_refresh_token(refresh_token))
        if stored is None or stored.revoked_at is not None:
            raise AuthError(401, "Invalid refresh token")
        expires_at = stored.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= datetime.now(UTC):
            raise AuthError(401, "Invalid refresh token")
        return stored
