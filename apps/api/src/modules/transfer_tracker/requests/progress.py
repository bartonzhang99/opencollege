from pydantic import Field, field_validator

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

    @field_validator("target_school_ids")
    @classmethod
    def school_ids_fit_column(cls, value: list[str]) -> list[str]:
        for school_id in value:
            if not school_id or len(school_id) > 64:
                raise ValueError("Each target school id must be 1 to 64 characters")
        return value

    @field_validator("course_statuses", "cal_getc_statuses")
    @classmethod
    def status_keys_fit_column(cls, value: dict[str, CourseStatusRequest]) -> dict[str, CourseStatusRequest]:
        for key in value:
            if not key or len(key) > 64:
                raise ValueError("Each status key must be 1 to 64 characters")
        return value
