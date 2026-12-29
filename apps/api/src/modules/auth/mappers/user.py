from src.modules.auth.dtos.user import (
    FREE_COUNSELOR_QUOTA,
    PlanTier,
    PreferredLocale,
    UserDto,
)
from src.modules.auth.models.user import User
from src.modules.auth.responses.user import UserResponse


def as_plan_tier(value: str) -> PlanTier:
    if value in {"free", "pro_monthly", "cycle_pass"}:
        return value  # type: ignore[return-value]
    return "free"


def as_locale(value: str) -> PreferredLocale:
    if value == "zh-Hans":
        return "zh-Hans"
    return "en"


def quota_limit_for(plan_tier: str) -> int | None:
    if plan_tier in {"pro_monthly", "cycle_pass"}:
        return None
    return FREE_COUNSELOR_QUOTA


def to_dto(entity: User) -> UserDto:
    return UserDto(
        id=entity.id,
        email=entity.email,
        email_verified_at=entity.email_verified_at,
        password_hash=entity.password_hash,
        google_sub=entity.google_sub,
        display_name=entity.display_name,
        preferred_locale=as_locale(entity.preferred_locale),
        plan_tier=as_plan_tier(entity.plan_tier),
        counselor_queries_used=entity.counselor_queries_used,
        is_active=entity.is_active,
        token_version=entity.token_version,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


def to_entity(dto: UserDto) -> User:
    return User(
        id=dto.id,
        email=dto.email,
        email_verified_at=dto.email_verified_at,
        password_hash=dto.password_hash,
        google_sub=dto.google_sub,
        display_name=dto.display_name,
        preferred_locale=dto.preferred_locale,
        plan_tier=dto.plan_tier,
        counselor_queries_used=dto.counselor_queries_used,
        is_active=dto.is_active,
        token_version=dto.token_version,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def to_response(dto: UserDto, *, profile_id: str | None) -> UserResponse:
    return UserResponse(
        id=dto.id,
        email=dto.email,
        email_verified=dto.email_verified_at is not None,
        display_name=dto.display_name,
        preferred_locale=dto.preferred_locale,
        plan_tier=dto.plan_tier,
        counselor_queries_used=dto.counselor_queries_used,
        counselor_quota_limit=quota_limit_for(dto.plan_tier),
        profile_id=profile_id,
        is_active=dto.is_active,
        created_at=dto.created_at,
    )
