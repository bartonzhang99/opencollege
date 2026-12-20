from datetime import UTC, datetime

from src.models.orm import RefreshToken, User, new_uuid, utcnow
from src.repositories.refresh_token import RefreshTokenRepository
from src.repositories.student_profile import StudentProfileRepository
from src.repositories.user import UserRepository
from src.schemas.auth import (
    FREE_COUNSELOR_QUOTA,
    AuthResponse,
    PlanTier,
    PreferredLocale,
    TokenRefreshResponse,
    UserResponse,
)
from src.services.passwords import hash_password, normalize_email, verify_password
from src.services.tokens import (
    create_access_token,
    create_refresh_token_value,
    hash_refresh_token,
    refresh_expiry,
)


class AuthError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def quota_limit_for(plan_tier: str) -> int | None:
    if plan_tier in {"pro_monthly", "cycle_pass"}:
        return None
    return FREE_COUNSELOR_QUOTA


def as_plan_tier(value: str) -> PlanTier:
    if value in {"free", "pro_monthly", "cycle_pass"}:
        return value  # type: ignore[return-value]
    return "free"


def as_locale(value: str) -> PreferredLocale:
    if value == "zh-Hans":
        return "zh-Hans"
    return "en"


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        refresh_tokens: RefreshTokenRepository,
        profiles: StudentProfileRepository,
    ) -> None:
        self._users = users
        self._refresh_tokens = refresh_tokens
        self._profiles = profiles

    async def to_user_response(self, user: User) -> UserResponse:
        profile = await self._profiles.get_latest_for_user(user.id)
        return UserResponse(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
            preferred_locale=as_locale(user.preferred_locale),
            plan_tier=as_plan_tier(user.plan_tier),
            counselor_queries_used=user.counselor_queries_used,
            counselor_quota_limit=quota_limit_for(user.plan_tier),
            profile_id=profile.id if profile is not None else None,
            is_active=user.is_active,
            created_at=user.created_at,
        )

    async def register(
        self,
        *,
        email: str,
        password: str,
        display_name: str | None,
        preferred_locale: PreferredLocale | None,
        claim_profile_id: str | None,
    ) -> AuthResponse:
        normalized = normalize_email(email)
        existing = await self._users.get_by_email(normalized)
        if existing is not None:
            raise AuthError(409, "An account with this email already exists")
        now = utcnow()
        user = User(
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
        await self._users.add(user)
        await self._claim_profile(user.id, claim_profile_id)
        return await self._issue_session(user)

    async def login(
        self,
        *,
        email: str,
        password: str,
        claim_profile_id: str | None,
    ) -> AuthResponse:
        normalized = normalize_email(email)
        user = await self._users.get_by_email(normalized)
        password_ok = verify_password(password, user.password_hash if user is not None else None)
        if user is None or not password_ok or not user.is_active:
            raise AuthError(401, "Invalid email or password")
        await self._claim_profile(user.id, claim_profile_id)
        return await self._issue_session(user)

    async def refresh(self, refresh_token: str) -> TokenRefreshResponse:
        stored = await self._active_refresh_token(refresh_token)
        user = await self._users.get_by_id(stored.user_id)
        if user is None or not user.is_active:
            raise AuthError(401, "Invalid refresh token")
        await self._refresh_tokens.revoke(stored)
        issued = await self._issue_session(user)
        return TokenRefreshResponse(
            access_token=issued.access_token,
            refresh_token=issued.refresh_token,
            token_type="bearer",
        )

    async def logout(self, refresh_token: str) -> None:
        stored = await self._refresh_tokens.get_by_hash(hash_refresh_token(refresh_token))
        if stored is not None and stored.revoked_at is None:
            await self._refresh_tokens.revoke(stored)

    async def get_user(self, user_id: str) -> User:
        user = await self._users.get_by_id(user_id)
        if user is None or not user.is_active:
            raise AuthError(401, "Invalid or expired token")
        return user

    async def _claim_profile(self, user_id: str, claim_profile_id: str | None) -> None:
        if not claim_profile_id:
            return
        await self._profiles.claim_if_unattached(claim_profile_id, user_id)

    async def _issue_session(self, user: User) -> AuthResponse:
        refresh_value = create_refresh_token_value()
        await self._refresh_tokens.add(
            RefreshToken(
                id=new_uuid(),
                user_id=user.id,
                token_hash=hash_refresh_token(refresh_value),
                expires_at=refresh_expiry(),
                revoked_at=None,
                created_at=utcnow(),
            )
        )
        return AuthResponse(
            user=await self.to_user_response(user),
            access_token=create_access_token(user.id),
            refresh_token=refresh_value,
            token_type="bearer",
        )

    async def _active_refresh_token(self, refresh_token: str) -> RefreshToken:
        stored = await self._refresh_tokens.get_by_hash(hash_refresh_token(refresh_token))
        if stored is None or stored.revoked_at is not None:
            raise AuthError(401, "Invalid refresh token")
        expires_at = stored.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= datetime.now(UTC):
            raise AuthError(401, "Invalid refresh token")
        return stored
