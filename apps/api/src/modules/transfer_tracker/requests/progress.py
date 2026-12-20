from pydantic import Field

from src.modules.transfer_tracker.dtos.plan import CourseStatus
from src.schemas.requests import ApiRequestModel


class CourseStatusRequest(ApiRequestModel):
    status: CourseStatus
    grade: str | None = Field(default=None, max_length=8)


class SaveTransferProgressRequest(ApiRequestModel):
    profile_id: str | None = Field(default=None, max_length=36)
    cc_id: str = Field(min_length=1, max_length=64)
    major_slug: str = Field(min_length=1, max_length=64)
    target_school_ids: list[str] = Field(min_length=1)
    current_gpa: float = Field(ge=0, le=4.0)
    completed_transferable_units: float = Field(ge=0, le=200)
    english_completed_count: int | None = Field(default=None, ge=0, le=2)
    math_completed: bool | None = None
    course_statuses: dict[str, CourseStatusRequest] = Field(default_factory=dict)
    cal_getc_statuses: dict[str, CourseStatusRequest] = Field(default_factory=dict)
