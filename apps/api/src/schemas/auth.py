from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from src.schemas.api import StudentProfile

PlanTier = Literal["free", "pro_monthly", "cycle_pass"]
PreferredLocale = Literal["en", "zh-Hans"]

FREE_COUNSELOR_QUOTA = 10
ANONYMOUS_COUNSELOR_QUOTA = 3


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=120)
    preferred_locale: PreferredLocale | None = None
    claim_profile_id: str | None = Field(default=None, max_length=36)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    claim_profile_id: str | None = Field(default=None, max_length=36)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=16, max_length=512)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=16, max_length=512)


class UserResponse(BaseModel):
    id: str
    email: str
    display_name: str | None
    preferred_locale: PreferredLocale
    plan_tier: PlanTier
    counselor_queries_used: int
    counselor_quota_limit: int | None
    profile_id: str | None
    is_active: bool
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserResponse
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"


class TokenRefreshResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"


class SavedProfileResponse(BaseModel):
    id: str
    user_id: str | None
    profile: StudentProfile


class CounselorQuotaError(BaseModel):
    code: Literal["counselor_quota_exceeded"] = "counselor_quota_exceeded"
    message: str
    plan_tier: PlanTier | Literal["anonymous"]
    counselor_queries_used: int
    counselor_quota_limit: int
    upgrade_required: bool = True
