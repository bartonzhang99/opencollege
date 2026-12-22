from datetime import date

from pydantic import Field, field_validator

from src.modules.application_plan.dtos.plan import Pathway, TaskStatus
from src.modules.portfolios.dtos.portfolio import Scope, Stage
from src.schemas.requests import ApiRequestModel


class CreatePortfolioRequest(ApiRequestModel):
    profile_id: str | None = Field(default=None, max_length=36)
    name: str = Field(min_length=1, max_length=80)
    pathway: Pathway
    entry_term: str = Field(min_length=1, max_length=32)
    major_slug: str = Field(min_length=1, max_length=64)
    school_ids: list[str] = Field(min_length=1, max_length=8)
    cc_id: str | None = Field(default=None, max_length=64)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name is required")
        return stripped


class RenamePortfolioRequest(ApiRequestModel):
    profile_id: str | None = Field(default=None, max_length=36)
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name is required")
        return stripped


class AddPortfolioSchoolRequest(ApiRequestModel):
    profile_id: str | None = Field(default=None, max_length=36)
    school_id: str = Field(min_length=1, max_length=64)


class AddSchoolToPortfolioRequest(ApiRequestModel):
    profile_id: str | None = Field(default=None, max_length=36)
    school_id: str = Field(min_length=1, max_length=64)
    portfolio_id: str | None = Field(default=None, max_length=36)


class UpdatePortfolioStepRequest(ApiRequestModel):
    profile_id: str | None = Field(default=None, max_length=36)
    status: TaskStatus


class CreatePortfolioStepRequest(ApiRequestModel):
    profile_id: str | None = Field(default=None, max_length=36)
    title: str = Field(min_length=1, max_length=240)
    scope: Scope = "shared"
    stage: Stage = "materials"
    school_id: str | None = Field(default=None, max_length=64)
    minutes: int = Field(default=20, ge=5, le=180)
    due_date: date | None = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Title is required")
        return stripped
