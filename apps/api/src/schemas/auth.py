from typing import Literal

from pydantic import BaseModel

from src.modules.auth.dtos.user import ANONYMOUS_COUNSELOR_QUOTA, FREE_COUNSELOR_QUOTA, PlanTier
from src.schemas.api import StudentProfile

__all__ = [
    "ANONYMOUS_COUNSELOR_QUOTA",
    "CounselorQuotaError",
    "FREE_COUNSELOR_QUOTA",
    "SavedProfileResponse",
]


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
