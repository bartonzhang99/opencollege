from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal

Pathway = Literal["direct_undergrad", "ca_cc_transfer"]
TaskStatus = Literal["todo", "in_progress", "done"]
SchoolKind = Literal["uc", "csu", "private"]
TimelineGroupKey = Literal[
    "summer",
    "september",
    "october",
    "november",
    "december",
    "january",
    "spring",
    "visa",
]


@dataclass(frozen=True)
class LocalizedTextDto:
    en: str
    zh_hans: str


@dataclass(frozen=True)
class CitationDto:
    source_name: str
    source_url: str
    cycle_year: str
    last_verified: str
    snippet: str


@dataclass(frozen=True)
class ApplicationPlanDto:
    id: str
    profile_id: str
    user_id: str | None
    pathway: Pathway
    entry_term: str
    major_slug: str
    target_school_ids: list[str]
    cc_id: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class ApplicationPlanTaskDto:
    id: str
    plan_id: str
    school_id: str | None
    template_key: str | None
    title: LocalizedTextDto
    description: LocalizedTextDto
    status: TaskStatus
    due_date: date | None
    notes: str
    citation: CitationDto | None
    sort_order: int
    is_custom: bool
    estimated_hours: float | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class SchoolOptionDto:
    id: str
    name: LocalizedTextDto
    kind: SchoolKind
    tag_participates: bool
    pathways: tuple[Pathway, ...]
    citation: CitationDto


@dataclass(frozen=True)
class CollegeOptionDto:
    id: str
    name: LocalizedTextDto
    citation: CitationDto


@dataclass(frozen=True)
class MajorOptionDto:
    slug: str
    name: LocalizedTextDto


@dataclass(frozen=True)
class PlanOptionsDto:
    pathways: tuple[Pathway, ...]
    entry_terms: tuple[str, ...]
    majors: list[MajorOptionDto]
    schools: list[SchoolOptionDto]
    community_colleges: list[CollegeOptionDto]


@dataclass(frozen=True)
class SchoolSummaryDto:
    id: str
    name: LocalizedTextDto
    kind: SchoolKind
    tag_participates: bool
    application_deadline: date | None
    readiness_pct: float
    completed_count: int
    total_count: int
    pathway_badge: LocalizedTextDto
    citation: CitationDto
    tasks: list[ApplicationPlanTaskDto]


@dataclass(frozen=True)
class TimelineGroupDto:
    key: TimelineGroupKey
    label: LocalizedTextDto
    completed_count: int
    total_count: int
    tasks: list[ApplicationPlanTaskDto]


@dataclass(frozen=True)
class TransferTrackerLinkDto:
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


@dataclass(frozen=True)
class PlanSummaryDto:
    overall_readiness_pct: float
    completed_count: int
    total_count: int
    next_up: list[ApplicationPlanTaskDto]
    timeline_groups: list[TimelineGroupDto]
    schools: list[SchoolSummaryDto]
    transfer_tracker: TransferTrackerLinkDto | None = None


@dataclass(frozen=True)
class HydratedApplicationPlanDto:
    has_plan: bool
    profile_id: str | None
    pathway: Pathway | None
    entry_term: str | None
    major_slug: str | None
    target_school_ids: list[str]
    cc_id: str | None
    tasks: list[ApplicationPlanTaskDto]
    summary: PlanSummaryDto | None
    options: PlanOptionsDto
    citations: list[CitationDto] = field(default_factory=list)
