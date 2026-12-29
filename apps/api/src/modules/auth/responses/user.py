from datetime import datetime

from pydantic import BaseModel

from src.modules.auth.dtos.user import PlanTier, PreferredLocale


class UserResponse(BaseModel):
    id: str
    email: str
    email_verified: bool
    display_name: str | None
    preferred_locale: PreferredLocale
    plan_tier: PlanTier
    counselor_queries_used: int
    counselor_quota_limit: int | None
    profile_id: str | None
    is_active: bool
    created_at: datetime
