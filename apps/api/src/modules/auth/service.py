from dataclasses import replace
from datetime import UTC, datetime

from src.integrations.google_auth.dtos import GoogleIdentityDto
from src.integrations.google_auth.wrapper import GoogleAuthVerifier
from src.models.ids import new_uuid, utcnow
from src.modules.auth.dtos.refresh_token import RefreshTokenDto
from src.modules.auth.dtos.session import TokenPairDto
from src.modules.auth.dtos.user import PreferredLocale, UserDto
from src.modules.auth.errors import AuthError, DuplicateEmailError
from src.modules.auth.passwords import hash_password, normalize_email, verify_password
from src.modules.auth.repository import RefreshTokenRepository, UserRepository
from src.modules.auth.tokens import (
    create_access_token,
    create_refresh_token_value,
    decode_access_token,
    hash_refresh_token,
    refresh_expiry,
)


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        refresh_tokens: RefreshTokenRepository,
        google_auth: GoogleAuthVerifier,
    ) -> None:
        self._users = users
        self._refresh_tokens = refresh_tokens
        self._google_auth = google_auth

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
            google_sub=None,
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
        if user is None or user.password_hash is None or not password_ok or not user.is_active:
            raise AuthError(401, "Invalid email or password")
        # A Google sign-in may have removed this password while it was being checked.
        locked = await self._users.lock_by_id(user.id)
        if locked is None or not locked.is_active or locked.password_hash != user.password_hash:
            raise AuthError(401, "Invalid email or password")
        return locked

    def verify_google_id_token(self, id_token: str) -> GoogleIdentityDto:
        return self._google_auth.verify_id_token(id_token)

    async def authenticate_google_identity(
        self,
        *,
        identity: GoogleIdentityDto,
        preferred_locale: PreferredLocale | None,
    ) -> UserDto:
        if not identity.email_verified:
            raise AuthError(401, "Invalid Google credential")
        user = await self._users.find_by_google_sub(identity.sub)
        if user is None:
            user = await self._link_or_create_google_user(identity, preferred_locale)
        elif user.password_hash is not None:
            # Linked before linking removed the password.
            user = await self._link_google_identity(user.id, identity)
        if not user.is_active:
            raise AuthError(401, "Invalid Google credential")
        return user

    async def _link_or_create_google_user(
        self,
        identity: GoogleIdentityDto,
        preferred_locale: PreferredLocale | None,
    ) -> UserDto:
        existing = await self._users.find_by_email(normalize_email(identity.email))
        if existing is not None:
            return await self._link_google_identity(existing.id, identity)
        now = utcnow()
        display_name = identity.display_name.strip() if identity.display_name else None
        user = UserDto(
            id=new_uuid(),
            email=normalize_email(identity.email),
            password_hash=None,
            google_sub=identity.sub,
            display_name=display_name or None,
            preferred_locale=preferred_locale or "en",
            plan_tier="free",
            counselor_queries_used=0,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        return await self._users.insert(user)

    async def _link_google_identity(self, user_id: str, identity: GoogleIdentityDto) -> UserDto:
        """Hand the account to the person who proved that they own its email.

        Registration doesn't verify the email, so someone else may have set the password. The
        password and every session from before stop working.
        """
        user = await self._users.lock_by_id(user_id)
        if user is None or (user.google_sub and user.google_sub != identity.sub):
            raise AuthError(401, "Invalid Google credential")
        if user.google_sub == identity.sub and user.password_hash is None:
            return user  # A parallel sign-in finished this first.
        await self._refresh_tokens.revoke_all_for_user(user.id)
        return await self._users.update(
            replace(user, google_sub=identity.sub, password_hash=None, token_version=user.token_version + 1)
        )

    async def authenticate_access_token(self, access_token: str) -> UserDto:
        claims = decode_access_token(access_token)
        if claims is None:
            raise AuthError(401, "Invalid or expired token")
        user = await self.get_active_user(claims.user_id)
        if user.token_version != claims.token_version:
            raise AuthError(401, "Invalid or expired token")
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
            access_token=create_access_token(user.id, user.token_version),
            refresh_token=refresh_value,
        )

    async def rotate_refresh_token(self, refresh_token: str) -> TokenPairDto:
        stored = await self._require_active_refresh_token(refresh_token)
        user = await self._users.lock_by_id(stored.user_id)
        if user is None or not user.is_active or not await self._refresh_tokens.revoke_if_active(stored.id):
            raise AuthError(401, "Invalid refresh token")
        return await self.issue_token_pair(user)

    async def revoke_refresh_token(self, refresh_token: str) -> None:
        stored = await self._refresh_tokens.find_by_token_hash(hash_refresh_token(refresh_token))
        if stored is not None:
            await self._refresh_tokens.revoke_if_active(stored.id)

    async def _require_active_refresh_token(self, refresh_token: str) -> RefreshTokenDto:
        stored = await self._refresh_tokens.find_by_token_hash(hash_refresh_token(refresh_token))
        if stored is None or stored.revoked_at is not None:
            raise AuthError(401, "Invalid refresh token")
        if stored.expires_at <= datetime.now(UTC):
            raise AuthError(401, "Invalid refresh token")
        return stored
