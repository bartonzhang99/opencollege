from datetime import date

from src.modules.application_plan.dtos.plan import LocalizedTextDto as PlanTextDto
from src.modules.application_plan.mappers.plan import localized_to_response, options_to_response
from src.modules.application_plan.responses.plan import LocalizedTextResponse
from src.modules.portfolios.dtos.portfolio import (
    HeroDto,
    LocalizedTextDto,
    MilestoneDto,
    PortfolioCardDto,
    PortfolioDashboardDto,
    PortfolioMutationDto,
    QuickWinDto,
    SchoolProgressDto,
    StageProgressDto,
    StepViewDto,
    TransferSnapshotDto,
    WorkspaceDto,
)
from src.modules.portfolios.models.portfolio import (
    PortfolioActivityDayRecord,
    PortfolioSchoolRecord,
    PortfolioStepRecord,
    SchoolPortfolioRecord,
)
from src.modules.portfolios.responses.portfolio import (
    HeroResponse,
    MilestoneResponse,
    PortfolioCardResponse,
    PortfolioDashboardResponse,
    PortfolioMutationResponse,
    PortfolioWorkspaceResponse,
    QuickWinResponse,
    SchoolProgressResponse,
    StageProgressResponse,
    StepViewResponse,
    TransferSnapshotResponse,
)
from src.modules.portfolios.dtos.portfolio import PortfolioDto, PortfolioSchoolDto, PortfolioStepDto


def _iso(value: date | None) -> str | None:
    return value.isoformat() if value is not None else None


def _text(dto: LocalizedTextDto) -> LocalizedTextResponse:
    return localized_to_response(PlanTextDto(en=dto.en, zh_hans=dto.zh_hans))


def portfolio_to_dto(entity: SchoolPortfolioRecord) -> PortfolioDto:
    from src.modules.application_plan.mappers.plan import as_pathway

    return PortfolioDto(
        id=entity.id,
        profile_id=entity.profile_id,
        user_id=entity.user_id,
        name=LocalizedTextDto(en=entity.name_en, zh_hans=entity.name_zh),
        pathway=as_pathway(entity.pathway),
        entry_term=entity.entry_term,
        major_slug=entity.major_slug,
        cc_id=entity.cc_id,
        sort_order=entity.sort_order,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


def portfolio_to_entity(dto: PortfolioDto) -> SchoolPortfolioRecord:
    return SchoolPortfolioRecord(
        id=dto.id,
        profile_id=dto.profile_id,
        user_id=dto.user_id,
        name_en=dto.name.en,
        name_zh=dto.name.zh_hans,
        pathway=dto.pathway,
        entry_term=dto.entry_term,
        major_slug=dto.major_slug,
        cc_id=dto.cc_id,
        sort_order=dto.sort_order,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def school_to_dto(entity: PortfolioSchoolRecord) -> PortfolioSchoolDto:
    tier = entity.tier if entity.tier in {"reach", "match", "safety"} else "match"
    return PortfolioSchoolDto(
        id=entity.id,
        portfolio_id=entity.portfolio_id,
        school_id=entity.school_id,
        tier=tier,  # type: ignore[arg-type]
        sort_order=entity.sort_order,
    )


def school_to_entity(dto: PortfolioSchoolDto) -> PortfolioSchoolRecord:
    return PortfolioSchoolRecord(
        id=dto.id,
        portfolio_id=dto.portfolio_id,
        school_id=dto.school_id,
        tier=dto.tier,
        sort_order=dto.sort_order,
    )


def _as_stage(value: str) -> str:
    if value in {"academics", "materials", "specifics", "submit"}:
        return value
    return "materials"


def _scope(value: str) -> str:
    if value in {"shared", "school", "submission"}:
        return value
    return "shared"


def _status(value: str) -> str:
    if value in {"todo", "in_progress", "done"}:
        return value
    return "todo"


def step_to_dto(entity: PortfolioStepRecord) -> PortfolioStepDto:
    return PortfolioStepDto(
        id=entity.id,
        portfolio_id=entity.portfolio_id,
        school_id=entity.school_id,
        template_key=entity.template_key,
        stage=_as_stage(entity.stage),  # type: ignore[arg-type]
        scope=_scope(entity.scope),  # type: ignore[arg-type]
        title=LocalizedTextDto(en=entity.title_en, zh_hans=entity.title_zh),
        tip=LocalizedTextDto(en=entity.tip_en, zh_hans=entity.tip_zh),
        status=_status(entity.status),  # type: ignore[arg-type]
        due_date=entity.due_date,
        minutes=entity.minutes,
        sort_order=entity.sort_order,
        is_custom=entity.is_custom,
        source_label=entity.source_label,
        source_url=entity.source_url,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


def step_to_entity(dto: PortfolioStepDto) -> PortfolioStepRecord:
    return PortfolioStepRecord(
        id=dto.id,
        portfolio_id=dto.portfolio_id,
        school_id=dto.school_id,
        template_key=dto.template_key,
        stage=dto.stage,
        scope=dto.scope,
        title_en=dto.title.en,
        title_zh=dto.title.zh_hans,
        tip_en=dto.tip.en,
        tip_zh=dto.tip.zh_hans,
        status=dto.status,
        due_date=dto.due_date,
        minutes=dto.minutes,
        sort_order=dto.sort_order,
        is_custom=dto.is_custom,
        source_label=dto.source_label,
        source_url=dto.source_url,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def activity_date(entity: PortfolioActivityDayRecord) -> date:
    return entity.activity_date


def _school(dto: SchoolProgressDto) -> SchoolProgressResponse:
    return SchoolProgressResponse(
        id=dto.id,
        name=_text(dto.name),
        kind=dto.kind,
        tier=dto.tier,
        highlight=_text(dto.highlight),
        tag_participates=dto.tag_participates,
        deadline=_iso(dto.deadline),
        readiness_pct=dto.readiness_pct,
        completed_count=dto.completed_count,
        total_count=dto.total_count,
        status_key=dto.status_key,
        status=_text(dto.status),
    )


def _card(dto: PortfolioCardDto) -> PortfolioCardResponse:
    return PortfolioCardResponse(
        id=dto.id,
        name=_text(dto.name),
        pathway=dto.pathway,
        entry_term=dto.entry_term,
        major_slug=dto.major_slug,
        cc_id=dto.cc_id,
        readiness_pct=dto.readiness_pct,
        completed_count=dto.completed_count,
        total_count=dto.total_count,
        next_deadline=_iso(dto.next_deadline),
        schools=[_school(item) for item in dto.schools],
    )


def _milestone(dto: MilestoneDto) -> MilestoneResponse:
    return MilestoneResponse(
        key=dto.key,
        title=_text(dto.title),
        detail=_text(dto.detail),
        unlocked=dto.unlocked,
    )


def _hero(dto: HeroDto) -> HeroResponse:
    return HeroResponse(
        readiness_pct=dto.readiness_pct,
        stage_key=dto.stage_key,
        stage=_text(dto.stage),
        steps_completed=dto.steps_completed,
        steps_total=dto.steps_total,
        streak_days=dto.streak_days,
        milestones_reached=dto.milestones_reached,
        milestones_total=dto.milestones_total,
    )


def _quick_win(dto: QuickWinDto | None) -> QuickWinResponse | None:
    if dto is None:
        return None
    return QuickWinResponse(
        step_id=dto.step_id,
        portfolio_id=dto.portfolio_id,
        portfolio_name=_text(dto.portfolio_name),
        title=_text(dto.title),
        tip=_text(dto.tip),
        minutes=dto.minutes,
        schools_moved=dto.schools_moved,
        scope=dto.scope,
        status=dto.status,
        action=dto.action,
    )


def _transfer(dto: TransferSnapshotDto | None) -> TransferSnapshotResponse | None:
    if dto is None:
        return None
    return TransferSnapshotResponse(
        present=dto.present,
        href=dto.href,
        cc_id=dto.cc_id,
        major_slug=dto.major_slug,
        transferable_units_completed=dto.transferable_units_completed,
        transferable_units_target=dto.transferable_units_target,
        major_prep_completed=dto.major_prep_completed,
        major_prep_total=dto.major_prep_total,
        cal_getc_completed=dto.cal_getc_completed,
        cal_getc_total=dto.cal_getc_total,
    )


def _stage_view(dto: StageProgressDto) -> StageProgressResponse:
    return StageProgressResponse(
        key=dto.key,
        label=_text(dto.label),
        completed_count=dto.completed_count,
        total_count=dto.total_count,
        state=dto.state,
    )


def _step(dto: StepViewDto) -> StepViewResponse:
    return StepViewResponse(
        id=dto.id,
        portfolio_id=dto.portfolio_id,
        school_id=dto.school_id,
        school_name=_text(dto.school_name) if dto.school_name is not None else None,
        template_key=dto.template_key,
        stage=dto.stage,
        scope=dto.scope,
        title=_text(dto.title),
        tip=_text(dto.tip),
        status=dto.status,
        due_date=_iso(dto.due_date),
        minutes=dto.minutes,
        sort_order=dto.sort_order,
        is_custom=dto.is_custom,
        schools_moved=dto.schools_moved,
        source_label=dto.source_label,
        source_url=dto.source_url,
    )


def dashboard_to_response(dto: PortfolioDashboardDto) -> PortfolioDashboardResponse:
    return PortfolioDashboardResponse(
        profile_id=dto.profile_id,
        has_portfolios=dto.has_portfolios,
        hero=_hero(dto.hero),
        quick_win=_quick_win(dto.quick_win),
        portfolios=[_card(item) for item in dto.portfolios],
        milestones=[_milestone(item) for item in dto.milestones],
        transfer=_transfer(dto.transfer),
        options=options_to_response(dto.options),
    )


def workspace_to_response(dto: WorkspaceDto) -> PortfolioWorkspaceResponse:
    return PortfolioWorkspaceResponse(
        profile_id=dto.profile_id,
        portfolio=_card(dto.portfolio),
        stages=[_stage_view(item) for item in dto.stages],
        steps=[_step(item) for item in dto.steps],
        milestones=[_milestone(item) for item in dto.milestones],
        transfer=_transfer(dto.transfer),
    )


def mutation_to_response(dto: PortfolioMutationDto) -> PortfolioMutationResponse:
    return PortfolioMutationResponse(
        dashboard=dashboard_to_response(dto.dashboard),
        workspace=workspace_to_response(dto.workspace) if dto.workspace is not None else None,
        notice=dto.notice,
        notice_name=_text(dto.notice_name) if dto.notice_name is not None else None,
        unlocked_milestone_keys=list(dto.unlocked_milestone_keys),
    )
