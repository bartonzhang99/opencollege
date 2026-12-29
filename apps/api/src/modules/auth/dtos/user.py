from dataclasses import dataclass
from datetime import datetime
from typing import Literal

PlanTier = Literal["free", "pro_monthly", "cycle_pass"]
PreferredLocale = Literal["en", "zh-Hans"]

FREE_COUNSELOR_QUOTA = 10
ANONYMOUS_COUNSELOR_QUOTA = 3


@dataclass(frozen=True)
class UserDto:
    id: str
    email: str
    password_hash: str | None
    display_name: str | None
    preferred_locale: PreferredLocale
    plan_tier: PlanTier
    counselor_queries_used: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    google_sub: str | None = None
    token_version: int = 0
    email_verified_at: datetime | None = None
