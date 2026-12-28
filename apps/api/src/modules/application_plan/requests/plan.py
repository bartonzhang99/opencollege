from datetime import date

from pydantic import Field, field_validator

from src.modules.application_plan.dtos.plan import Pathway, TaskStatus
from src.schemas.requests import ApiRequestModel


class SetupApplicationPlanRequest(ApiRequestModel):
    profile_id: str | None = Field(default=None, max_length=36)
    pathway: Pathway
    entry_term: str = Field(min_length=1, max_length=32)
    major_slug: str = Field(min_length=1, max_length=64)
    target_school_ids: list[str] = Field(min_length=1, max_length=5)
    cc_id: str | None = Field(default=None, max_length=64)

    @field_validator("target_school_ids")
    @classmethod
    def school_ids_fit_column(cls, value: list[str]) -> list[str]:
        for school_id in value:
            if not school_id or len(school_id) > 64:
                raise ValueError("Each target school id must be 1 to 64 characters")
        return value


class UpdateApplicationPlanTaskRequest(ApiRequestModel):
    profile_id: str | None = Field(default=None, max_length=36)
    status: TaskStatus | None = None
    title: str | None = Field(default=None, min_length=1, max_length=240)
    due_date: date | None = None
    notes: str | None = Field(default=None, max_length=4000)
    estimated_hours: float | None = Field(default=None, ge=0, le=200)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


class CreateApplicationPlanTaskRequest(ApiRequestModel):
    profile_id: str | None = Field(default=None, max_length=36)
    title: str = Field(min_length=1, max_length=240)
    school_id: str | None = Field(default=None, max_length=64)
    due_date: date | None = None
    notes: str | None = Field(default=None, max_length=4000)
    estimated_hours: float | None = Field(default=None, ge=0, le=200)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Title is required")
        return stripped
