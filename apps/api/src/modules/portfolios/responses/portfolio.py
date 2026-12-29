from typing import Literal

from pydantic import BaseModel

from src.modules.application_plan.dtos.plan import Pathway, SchoolKind, TaskStatus
from src.modules.application_plan.responses.plan import PlanOptionsResponse
from src.modules.portfolios.dtos.portfolio import HeroStage, SchoolStatus, Scope, Stage, StageState, Tier
from src.shared.localized import LocalizedText


class SchoolProgressResponse(BaseModel):
    id: str
    name: LocalizedText
    kind: SchoolKind
    tier: Tier
    highlight: LocalizedText
    tag_participates: bool
    deadline: str | None
    readiness_pct: float
    completed_count: int
    total_count: int
    status_key: SchoolStatus
    status: LocalizedText


class PortfolioCardResponse(BaseModel):
    id: str
    name: LocalizedText
    pathway: Pathway
    entry_term: str
    major_slug: str
    cc_id: str | None
    readiness_pct: float
    completed_count: int
    total_count: int
    next_deadline: str | None
    schools: list[SchoolProgressResponse]


class MilestoneResponse(BaseModel):
    key: str
    title: LocalizedText
    detail: LocalizedText
    unlocked: bool


class HeroResponse(BaseModel):
    readiness_pct: float
    stage_key: HeroStage
    stage: LocalizedText
    steps_completed: int
    steps_total: int
    streak_days: int
    milestones_reached: int
    milestones_total: int


class QuickWinResponse(BaseModel):
    step_id: str
    portfolio_id: str
    portfolio_name: LocalizedText
    title: LocalizedText
    tip: LocalizedText
    minutes: int
    schools_moved: int
    scope: Scope
    status: TaskStatus
    action: Literal["start", "mark_done"]


class TransferSnapshotResponse(BaseModel):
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


class StageProgressResponse(BaseModel):
    key: Stage
    label: LocalizedText
    completed_count: int
    total_count: int
    state: StageState


class StepViewResponse(BaseModel):
    id: str
    portfolio_id: str
    school_id: str | None
    school_name: LocalizedText | None
    template_key: str | None
    stage: Stage
    scope: Scope
    title: LocalizedText
    tip: LocalizedText
    status: TaskStatus
    due_date: str | None
    minutes: int
    sort_order: int
    is_custom: bool
    schools_moved: int
    source_label: str | None
    source_url: str | None


class PortfolioDashboardResponse(BaseModel):
    profile_id: str | None
    has_portfolios: bool
    hero: HeroResponse
    quick_win: QuickWinResponse | None
    portfolios: list[PortfolioCardResponse]
    milestones: list[MilestoneResponse]
    transfer: TransferSnapshotResponse | None
    options: PlanOptionsResponse


class PortfolioWorkspaceResponse(BaseModel):
    profile_id: str
    portfolio: PortfolioCardResponse
    stages: list[StageProgressResponse]
    steps: list[StepViewResponse]
    milestones: list[MilestoneResponse]
    transfer: TransferSnapshotResponse | None


class PortfolioMutationResponse(BaseModel):
    dashboard: PortfolioDashboardResponse
    workspace: PortfolioWorkspaceResponse | None = None
    notice: Literal["added", "already_present"] | None = None
    notice_name: LocalizedText | None = None
    unlocked_milestone_keys: list[str] = []
