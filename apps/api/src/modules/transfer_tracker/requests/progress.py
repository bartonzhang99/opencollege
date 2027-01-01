import re

from pydantic import Field, field_validator

from src.modules.transfer_tracker.dtos.plan import CourseStatus
from src.schemas.requests import ApiRequestModel

# Catalog ids look like "calc-1" and "1A". The catalogs hold far fewer than this many.
_REQUIREMENT_KEY = re.compile(r"[A-Za-z0-9_.-]{1,64}")
_MAX_REQUIREMENTS = 200


class CourseStatusRequest(ApiRequestModel):
    status: CourseStatus
    grade: str | None = Field(default=None, max_length=8)

    @field_validator("grade")
    @classmethod
    def grade_can_be_stored(cls, value: str | None) -> str | None:
        if value is not None and not value.isprintable():
            raise ValueError("A grade cannot hold control characters")
        return value if value and value.strip() else None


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

    @field_validator("course_statuses", "cal_getc_statuses")
    @classmethod
    def statuses_can_be_stored(cls, value: dict[str, CourseStatusRequest]) -> dict[str, CourseStatusRequest]:
        if len(value) > _MAX_REQUIREMENTS:
            raise ValueError(f"At most {_MAX_REQUIREMENTS} statuses can be saved")
        if not all(_REQUIREMENT_KEY.fullmatch(key) for key in value):
            raise ValueError("Each key must be 1 to 64 letters, digits, dots, dashes or underscores")
        return value
