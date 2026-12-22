from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal

from src.modules.application_plan.dtos.plan import Pathway, PlanOptionsDto, SchoolKind, TaskStatus

Stage = Literal["academics", "materials", "specifics", "submit"]
Scope = Literal["shared", "school", "submission"]
Tier = Literal["reach", "match", "safety"]
HeroStage = Literal["getting_started", "making_progress", "strong_momentum", "ready_to_submit"]
SchoolStatus = Literal["just_starting", "in_progress", "almost_ready", "ready"]
StageState = Literal["complete", "current", "upcoming"]
Notice = Literal["added", "already_present"]


@dataclass(frozen=True)
class LocalizedTextDto:
    en: str
    zh_hans: str


@dataclass(frozen=True)
class PortfolioDto:
    id: str
    profile_id: str
    user_id: str | None
    name: LocalizedTextDto
    pathway: Pathway
    entry_term: str
    major_slug: str
    cc_id: str | None
    sort_order: int
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class PortfolioSchoolDto:
    id: str
    portfolio_id: str
    school_id: str
    tier: Tier
    sort_order: int


@dataclass(frozen=True)
class PortfolioStepDto:
    id: str
    portfolio_id: str
    school_id: str | None
    template_key: str | None
    stage: Stage
    scope: Scope
    title: LocalizedTextDto
    tip: LocalizedTextDto
    status: TaskStatus
    due_date: date | None
    minutes: int
    sort_order: int
    is_custom: bool
    source_label: str | None
    source_url: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class SchoolProgressDto:
    id: str
    name: LocalizedTextDto
    kind: SchoolKind
    tier: Tier
    highlight: LocalizedTextDto
    tag_participates: bool
    deadline: date | None
    readiness_pct: float
    completed_count: int
    total_count: int
    status_key: SchoolStatus
    status: LocalizedTextDto


@dataclass(frozen=True)
class StageProgressDto:
    key: Stage
    label: LocalizedTextDto
    completed_count: int
    total_count: int
    state: StageState


@dataclass(frozen=True)
class PortfolioCardDto:
    id: str
    name: LocalizedTextDto
    pathway: Pathway
    entry_term: str
    major_slug: str
    cc_id: str | None
    readiness_pct: float
    completed_count: int
    total_count: int
    next_deadline: date | None
    schools: list[SchoolProgressDto]


@dataclass(frozen=True)
class MilestoneDto:
    key: str
    title: LocalizedTextDto
    detail: LocalizedTextDto
    unlocked: bool


@dataclass(frozen=True)
class HeroDto:
    readiness_pct: float
    stage_key: HeroStage
    stage: LocalizedTextDto
    steps_completed: int
    steps_total: int
    streak_days: int
    milestones_reached: int
    milestones_total: int


@dataclass(frozen=True)
class QuickWinDto:
    step_id: str
    portfolio_id: str
    portfolio_name: LocalizedTextDto
    title: LocalizedTextDto
    tip: LocalizedTextDto
    minutes: int
    schools_moved: int
    scope: Scope
    status: TaskStatus
    action: Literal["start", "mark_done"]


@dataclass(frozen=True)
class TransferSnapshotDto:
    present: bool
    href: str
    cc_id: str | None
    major_slug: str | None
    transferable_units_completed: float | None
    transferable_units_target: float | None
    major_prep_completed: int | None
    major_prep_total: int | None
    cal_getc_completed: int | None
    cal_getc_total: int | None


@dataclass(frozen=True)
class StepViewDto:
    id: str
    portfolio_id: str
    school_id: str | None
    school_name: LocalizedTextDto | None
    template_key: str | None
    stage: Stage
    scope: Scope
    title: LocalizedTextDto
    tip: LocalizedTextDto
    status: TaskStatus
    due_date: date | None
    minutes: int
    sort_order: int
    is_custom: bool
    schools_moved: int
    source_label: str | None
    source_url: str | None


@dataclass(frozen=True)
class PortfolioDashboardDto:
    profile_id: str | None
    has_portfolios: bool
    hero: HeroDto
    quick_win: QuickWinDto | None
    portfolios: list[PortfolioCardDto]
    milestones: list[MilestoneDto]
    transfer: TransferSnapshotDto | None
    options: PlanOptionsDto


@dataclass(frozen=True)
class WorkspaceDto:
    profile_id: str
    portfolio: PortfolioCardDto
    stages: list[StageProgressDto]
    steps: list[StepViewDto]
    milestones: list[MilestoneDto]
    transfer: TransferSnapshotDto | None


@dataclass(frozen=True)
class PortfolioMutationDto:
    dashboard: PortfolioDashboardDto
    workspace: WorkspaceDto | None = None
    notice: Notice | None = None
    notice_name: LocalizedTextDto | None = None
    unlocked_milestone_keys: list[str] = field(default_factory=list)
