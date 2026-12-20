from typing import Literal

from pydantic import BaseModel, Field

from src.modules.application_plan.dtos.plan import Pathway, SchoolKind, TaskStatus, TimelineGroupKey


class LocalizedTextResponse(BaseModel):
    en: str
    zh_hans: str = Field(alias="zh-Hans")

    model_config = {"populate_by_name": True}


class CitationResponse(BaseModel):
    sourceName: str
    sourceUrl: str
    cycleYear: str
    lastVerified: str
    snippet: str


class ApplicationPlanTaskResponse(BaseModel):
    id: str
    school_id: str | None
    template_key: str | None
    title: LocalizedTextResponse
    description: LocalizedTextResponse
    status: TaskStatus
    due_date: str | None
    notes: str
    citation: CitationResponse | None
    sort_order: int
    is_custom: bool
    estimated_hours: float | None


class MajorOptionResponse(BaseModel):
    slug: str
    name: LocalizedTextResponse


class SchoolOptionResponse(BaseModel):
    id: str
    name: LocalizedTextResponse
    kind: SchoolKind
    tag_participates: bool
    pathways: list[Pathway]
    citation: CitationResponse


class CollegeOptionResponse(BaseModel):
    id: str
    name: LocalizedTextResponse
    citation: CitationResponse


class PlanOptionsResponse(BaseModel):
    pathways: list[Pathway]
    entry_terms: list[str]
    majors: list[MajorOptionResponse]
    schools: list[SchoolOptionResponse]
    community_colleges: list[CollegeOptionResponse]


class SchoolSummaryResponse(BaseModel):
    id: str
    name: LocalizedTextResponse
    kind: SchoolKind
    tag_participates: bool
    application_deadline: str | None
    readiness_pct: float
    completed_count: int
    total_count: int
    pathway_badge: LocalizedTextResponse
    citation: CitationResponse
    tasks: list[ApplicationPlanTaskResponse]


class TimelineGroupResponse(BaseModel):
    key: TimelineGroupKey
    label: LocalizedTextResponse
    completed_count: int
    total_count: int
    tasks: list[ApplicationPlanTaskResponse]


class TransferTrackerLinkResponse(BaseModel):
    present: bool
    href: str
    cc_id: str | None = None
    major_slug: str | None = None
    transferable_units_completed: float | None = None
    transferable_units_target: float | None = None
    major_prep_completed: int | None = None
    major_prep_total: int | None = None
    cal_getc_completed: int | None = None
    cal_getc_total: int | None = None


class PlanSummaryResponse(BaseModel):
    overall_readiness_pct: float
    completed_count: int
    total_count: int
    next_up: list[ApplicationPlanTaskResponse]
    timeline_groups: list[TimelineGroupResponse]
    schools: list[SchoolSummaryResponse]
    transfer_tracker: TransferTrackerLinkResponse | None = None


class ApplicationPlanResponse(BaseModel):
    has_plan: bool
    profile_id: str | None
    pathway: Pathway | None
    entry_term: str | None
    major_slug: str | None
    target_school_ids: list[str]
    cc_id: str | None
    tasks: list[ApplicationPlanTaskResponse]
    summary: PlanSummaryResponse | None
    options: PlanOptionsResponse
    citations: list[CitationResponse]
