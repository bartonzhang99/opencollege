
from pydantic import BaseModel

from src.modules.application_plan.dtos.plan import Pathway, SchoolKind, TaskStatus, TimelineGroupKey
from src.shared.citation import SourceCitation
from src.shared.localized import LocalizedText
from src.shared.major import MajorOption


class ApplicationPlanTaskResponse(BaseModel):
    id: str
    school_id: str | None
    template_key: str | None
    title: LocalizedText
    description: LocalizedText
    status: TaskStatus
    due_date: str | None
    notes: str
    citation: SourceCitation | None
    sort_order: int
    is_custom: bool
    estimated_hours: float | None


class SchoolOptionResponse(BaseModel):
    id: str
    name: LocalizedText
    kind: SchoolKind
    tag_participates: bool
    pathways: list[Pathway]
    citation: SourceCitation


class CollegeOptionResponse(BaseModel):
    id: str
    name: LocalizedText
    citation: SourceCitation


class PlanOptionsResponse(BaseModel):
    pathways: list[Pathway]
    entry_terms: list[str]
    majors: list[MajorOption]
    schools: list[SchoolOptionResponse]
    community_colleges: list[CollegeOptionResponse]


class SchoolSummaryResponse(BaseModel):
    id: str
    name: LocalizedText
    kind: SchoolKind
    tag_participates: bool
    application_deadline: str | None
    readiness_pct: float
    completed_count: int
    total_count: int
    pathway_badge: LocalizedText
    citation: SourceCitation
    tasks: list[ApplicationPlanTaskResponse]


class TimelineGroupResponse(BaseModel):
    key: TimelineGroupKey
    label: LocalizedText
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
    citations: list[SourceCitation]
