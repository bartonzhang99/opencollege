from collections import defaultdict
from dataclasses import replace
from datetime import date, timedelta

from src.models.ids import new_uuid, utcnow
from src.modules.application_plan.data.plan_catalog import (
    ENTRY_TERMS,
    college_by_id,
    major_by_slug,
    school_by_id,
)
from src.modules.application_plan.dtos.plan import ApplicationPlanDto, ApplicationPlanTaskDto, Pathway
from src.modules.application_plan.errors import ApplicationPlanError
from src.modules.application_plan.service import ApplicationPlanService, _application_year, _entry_year, _readiness
from src.modules.portfolios.data.catalog import (
    HERO_LABELS,
    SCHOOL_STATUS_LABELS,
    STAGE_LABELS,
    STARTER_PORTFOLIOS,
    classify,
    highlight_for,
    minutes_for,
    portfolio_names,
    skip_template,
    tier_for,
)
from src.modules.portfolios.dtos.portfolio import (
    HeroDto,
    MilestoneDto,
    PortfolioCardDto,
    PortfolioDashboardDto,
    PortfolioDto,
    PortfolioMutationDto,
    PortfolioSchoolDto,
    PortfolioStepDto,
    QuickWinDto,
    SchoolProgressDto,
    Scope,
    Stage,
    StageProgressDto,
    StepViewDto,
    TransferSnapshotDto,
    WorkspaceDto,
)
from src.modules.portfolios.errors import PortfolioError
from src.modules.portfolios.repository import (
    PortfolioActivityRepository,
    PortfolioRepository,
    PortfolioSchoolRepository,
    PortfolioStepRepository,
)
from src.modules.portfolios.requests.portfolio import (
    CreatePortfolioRequest,
    CreatePortfolioStepRequest,
    UpdatePortfolioStepRequest,
)
from src.modules.transfer_tracker.dtos.plan import HydratedPlanDto
from src.schemas.api import CcTransferProfile, StudentProfile, UndergradProfile
from src.shared.citation import citation_from_catalog
from src.shared.localized import LocalizedTextDto

STAGE_ORDER: tuple[Stage, ...] = ("academics", "materials", "specifics", "submit")


def _pair(value: tuple[str, str]) -> LocalizedTextDto:
    return LocalizedTextDto(value[0], value[1])


class PortfolioService:
    def __init__(
        self,
        portfolios: PortfolioRepository,
        schools: PortfolioSchoolRepository,
        steps: PortfolioStepRepository,
        activity: PortfolioActivityRepository,
        plans: ApplicationPlanService,
    ) -> None:
        self._portfolios = portfolios
        self._schools = schools
        self._steps = steps
        self._activity = activity
        self._plans = plans

    async def list_for_profile(self, profile_id: str) -> list[PortfolioDto]:
        return await self._portfolios.list_by_profile_id(profile_id)

    async def list_for_user(self, user_id: str) -> list[PortfolioDto]:
        return await self._portfolios.list_by_user_id(user_id)

    def assert_writable(self, portfolio: PortfolioDto, user_id: str | None) -> None:
        if portfolio.user_id is not None and user_id is not None and portfolio.user_id != user_id:
            raise PortfolioError(403, "This portfolio belongs to another account")
        if portfolio.user_id is not None and user_id is None:
            raise PortfolioError(401, "Sign in to update this saved portfolio")

    async def attach_to_user(self, profile_id: str, user_id: str) -> None:
        rows = await self._portfolios.list_by_profile_id(profile_id)
        for row in rows:
            if row.user_id == user_id:
                continue
            if row.user_id not in {None, user_id}:
                raise PortfolioError(403, "This portfolio belongs to another account")
            await self._portfolios.update(replace(row, user_id=user_id))

    async def ensure_seeded(
        self,
        *,
        profile_id: str,
        user_id: str | None,
        plan: ApplicationPlanDto | None,
        student: StudentProfile | None,
    ) -> list[PortfolioDto]:
        existing = await self._portfolios.list_by_profile_id(profile_id)
        if existing:
            return existing
        if plan is not None and plan.target_school_ids:
            await self._seed_groups(
                profile_id=profile_id,
                user_id=user_id,
                pathway=plan.pathway,
                entry_term=plan.entry_term,
                major_slug=plan.major_slug,
                cc_id=plan.cc_id,
                school_ids=plan.target_school_ids,
            )
            return await self._portfolios.list_by_profile_id(profile_id)
        if student is not None and self._profile_has_real_targets(student):
            await self._seed_from_student(profile_id=profile_id, user_id=user_id, student=student)
            return await self._portfolios.list_by_profile_id(profile_id)
        await self._seed_starters(profile_id=profile_id, user_id=user_id)
        return await self._portfolios.list_by_profile_id(profile_id)

    async def sync_transfer(self, portfolios: list[PortfolioDto], transfer: HydratedPlanDto | None) -> None:
        if transfer is None:
            return
        metrics = transfer.metrics
        for portfolio in portfolios:
            if portfolio.pathway != "ca_cc_transfer":
                continue
            if portfolio.cc_id and transfer.cc_id and portfolio.cc_id != transfer.cc_id:
                continue
            steps = await self._steps.list_by_portfolio_ids([portfolio.id])
            for step in steps:
                should_done = False
                if (
                    step.template_key == "transfer-units"
                    and metrics.transferable_units_completed + 1e-9 >= metrics.transferable_units_target
                ):
                    should_done = True
                elif (
                    step.template_key == "cal-getc"
                    and metrics.cal_getc_total > 0
                    and metrics.cal_getc_completed >= metrics.cal_getc_total
                ):
                    should_done = True
                elif (
                    step.template_key == "major-prep"
                    and portfolio.major_slug == transfer.major_slug
                    and metrics.major_prep_total > 0
                    and metrics.major_prep_completed >= metrics.major_prep_total
                ):
                    should_done = True
                if should_done and step.status != "done":
                    await self._steps.update(replace(step, status="done"))

    async def build_dashboard(
        self,
        *,
        profile_id: str | None,
        portfolios: list[PortfolioDto],
        transfer: HydratedPlanDto | None,
    ) -> PortfolioDashboardDto:
        schools, steps = await self._load_children(portfolios)
        streak = await self._streak(profile_id) if profile_id else 0
        cards = [
            self._card(portfolio, schools[portfolio.id], steps[portfolio.id])
            for portfolio in portfolios
        ]
        flat_steps = [step for portfolio in portfolios for step in steps[portfolio.id]]
        milestones = self._milestones(portfolios, schools, steps)
        return PortfolioDashboardDto(
            profile_id=profile_id,
            has_portfolios=bool(portfolios),
            hero=self._hero(flat_steps, milestones, streak),
            quick_win=self._quick_win(portfolios, schools, steps),
            portfolios=cards,
            milestones=milestones,
            transfer=self._transfer_snapshot(transfer, portfolios),
            options=self._plans.list_plan_options(),
        )

    async def build_workspace(
        self,
        portfolio: PortfolioDto,
        *,
        transfer: HydratedPlanDto | None,
        all_portfolios: list[PortfolioDto] | None = None,
    ) -> WorkspaceDto:
        portfolios = all_portfolios if all_portfolios is not None else [portfolio]
        schools, steps = await self._load_children(portfolios)
        milestones = self._milestones(portfolios, schools, steps)
        own_schools = schools[portfolio.id]
        own_steps = steps[portfolio.id]
        return WorkspaceDto(
            profile_id=portfolio.profile_id,
            portfolio=self._card(portfolio, own_schools, own_steps),
            stages=self._stages(own_steps),
            steps=[self._step_view(step, own_schools) for step in own_steps],
            milestones=milestones,
            transfer=self._transfer_snapshot(transfer, [portfolio]),
        )

    async def create_portfolio(
        self,
        *,
        profile_id: str,
        user_id: str | None,
        request: CreatePortfolioRequest,
    ) -> PortfolioDto:
        self._validate_setup(
            pathway=request.pathway,
            entry_term=request.entry_term,
            major_slug=request.major_slug,
            school_ids=request.school_ids,
            cc_id=request.cc_id,
        )
        existing = await self._portfolios.list_by_profile_id(profile_id)
        now = utcnow()
        portfolio = PortfolioDto(
            id=new_uuid(),
            profile_id=profile_id,
            user_id=user_id,
            name=LocalizedTextDto(request.name, request.name),
            pathway=request.pathway,
            entry_term=request.entry_term,
            major_slug=request.major_slug,
            cc_id=request.cc_id if request.pathway == "ca_cc_transfer" else None,
            sort_order=len(existing),
            created_at=now,
            updated_at=now,
        )
        saved = await self._portfolios.insert(portfolio)
        school_ids = list(dict.fromkeys(request.school_ids))
        await self._schools.insert_many(self._school_rows(saved.id, school_ids))
        await self._steps.insert_many(self._generated_steps(saved, school_ids))
        return saved

    async def rename_portfolio(
        self,
        portfolio: PortfolioDto,
        *,
        user_id: str | None,
        name: str,
    ) -> PortfolioDto:
        self.assert_writable(portfolio, user_id)
        return await self._portfolios.update(
            replace(portfolio, name=LocalizedTextDto(name, name))
        )

    async def delete_portfolio(self, portfolio: PortfolioDto, *, user_id: str | None) -> None:
        self.assert_writable(portfolio, user_id)
        await self._portfolios.delete_by_id(portfolio.id)

    async def add_school(
        self,
        portfolio: PortfolioDto,
        *,
        user_id: str | None,
        school_id: str,
    ) -> None:
        self.assert_writable(portfolio, user_id)
        school = school_by_id(school_id)
        if school is None or portfolio.pathway not in school["pathways"]:
            raise PortfolioError(400, "Unknown school for this portfolio pathway")
        current = await self._schools.list_by_portfolio_ids([portfolio.id])
        if any(item.school_id == school_id for item in current):
            return
        if len(current) >= 8:
            raise PortfolioError(400, "A portfolio can hold up to 8 schools")
        await self._schools.insert(
            PortfolioSchoolDto(
                id=new_uuid(),
                portfolio_id=portfolio.id,
                school_id=school_id,
                tier=tier_for(school),
                sort_order=len(current),
            )
        )
        school_ids = [item.school_id for item in current] + [school_id]
        await self._insert_missing_steps(portfolio, school_ids)

    async def remove_school(
        self,
        portfolio: PortfolioDto,
        *,
        user_id: str | None,
        school_id: str,
    ) -> None:
        self.assert_writable(portfolio, user_id)
        current = await self._schools.list_by_portfolio_ids([portfolio.id])
        if not any(item.school_id == school_id for item in current):
            raise PortfolioError(404, "School is not in this portfolio")
        if len(current) <= 1:
            raise PortfolioError(400, "A portfolio needs at least one school")
        await self._steps.delete_for_school(portfolio.id, school_id)
        await self._schools.delete_school(portfolio.id, school_id)

    async def add_school_anywhere(
        self,
        *,
        profile_id: str,
        user_id: str | None,
        school_id: str,
        portfolio_id: str | None,
        portfolios: list[PortfolioDto],
    ) -> tuple[PortfolioDto, bool]:
        school = school_by_id(school_id)
        if school is None:
            raise PortfolioError(400, "This campus is not on the application list yet")
        schools_by_portfolio = {
            item.id: await self._schools.list_by_portfolio_ids([item.id]) for item in portfolios
        }
        if portfolio_id is not None:
            target = next((item for item in portfolios if item.id == portfolio_id), None)
            if target is None:
                raise PortfolioError(404, "Portfolio not found")
            self.assert_writable(target, user_id)
            if any(row.school_id == school_id for row in schools_by_portfolio[target.id]):
                return target, True
            await self.add_school(target, user_id=user_id, school_id=school_id)
            return target, False

        for portfolio in portfolios:
            if any(row.school_id == school_id for row in schools_by_portfolio[portfolio.id]):
                return portfolio, True

        same_kind = [
            portfolio
            for portfolio in portfolios
            if portfolio.pathway in school["pathways"]
            and self._portfolio_kind(schools_by_portfolio[portfolio.id]) == school["kind"]
        ]
        if same_kind:
            target = same_kind[0]
            self.assert_writable(target, user_id)
            await self.add_school(target, user_id=user_id, school_id=school_id)
            return target, False

        pathway = school["pathways"][0]
        if school["kind"] != "private" and "ca_cc_transfer" in school["pathways"]:
            pathway = "ca_cc_transfer"
        elif "direct_undergrad" in school["pathways"]:
            pathway = "direct_undergrad"
        name_en, name_zh = portfolio_names(school["kind"], [school_id], pathway, "computer-science")
        created = await self.create_portfolio(
            profile_id=profile_id,
            user_id=user_id,
            request=CreatePortfolioRequest(
                name=name_en,
                pathway=pathway,
                entry_term="Fall 2028" if "Fall 2028" in ENTRY_TERMS else ENTRY_TERMS[0],
                major_slug="computer-science",
                school_ids=[school_id],
                cc_id="de-anza" if pathway == "ca_cc_transfer" else None,
            ),
        )
        if name_zh != name_en:
            created = await self._portfolios.update(replace(created, name=LocalizedTextDto(name_en, name_zh)))
        return created, False

    async def update_step(
        self,
        portfolio: PortfolioDto,
        *,
        user_id: str | None,
        step_id: str,
        request: UpdatePortfolioStepRequest,
        today: date | None = None,
    ) -> PortfolioStepDto:
        self.assert_writable(portfolio, user_id)
        step = await self._steps.find_by_id(step_id)
        if step is None or step.portfolio_id != portfolio.id:
            raise PortfolioError(404, "Step not found")
        updated = await self._steps.update(replace(step, status=request.status))
        if request.status == "done" and step.status != "done":
            await self._activity.record_day(portfolio.profile_id, today or utcnow().date())
        return updated

    async def add_custom_step(
        self,
        portfolio: PortfolioDto,
        *,
        user_id: str | None,
        request: CreatePortfolioStepRequest,
    ) -> PortfolioStepDto:
        self.assert_writable(portfolio, user_id)
        current_schools = await self._schools.list_by_portfolio_ids([portfolio.id])
        school_ids = {item.school_id for item in current_schools}
        if request.scope == "school" and (request.school_id is None or request.school_id not in school_ids):
            raise PortfolioError(400, "Choose a school in this portfolio for a school-specific step")
        if request.scope != "school" and request.school_id is not None:
            raise PortfolioError(400, "Shared and submission steps apply to the whole portfolio")
        existing = await self._steps.list_by_portfolio_ids([portfolio.id])
        now = utcnow()
        title = LocalizedTextDto(request.title, request.title)
        step = PortfolioStepDto(
            id=new_uuid(),
            portfolio_id=portfolio.id,
            school_id=request.school_id if request.scope == "school" else None,
            template_key=None,
            stage=request.stage,
            scope=request.scope,
            title=title,
            tip=title,
            status="todo",
            due_date=request.due_date,
            minutes=request.minutes,
            sort_order=len(existing) + 1,
            is_custom=True,
            source_label=None,
            source_url=None,
            created_at=now,
            updated_at=now,
        )
        return await self._steps.insert(step)

    async def delete_step(
        self,
        portfolio: PortfolioDto,
        *,
        user_id: str | None,
        step_id: str,
    ) -> None:
        self.assert_writable(portfolio, user_id)
        step = await self._steps.find_by_id(step_id)
        if step is None or step.portfolio_id != portfolio.id:
            raise PortfolioError(404, "Step not found")
        if not step.is_custom:
            raise PortfolioError(400, "Only custom steps can be deleted")
        await self._steps.delete_by_id(step_id)

    def unlocked_keys(self, milestones: list[MilestoneDto]) -> set[str]:
        return {item.key for item in milestones if item.unlocked}

    async def _load_children(
        self,
        portfolios: list[PortfolioDto],
    ) -> tuple[dict[str, list[PortfolioSchoolDto]], dict[str, list[PortfolioStepDto]]]:
        ids = [item.id for item in portfolios]
        schools: dict[str, list[PortfolioSchoolDto]] = defaultdict(list)
        steps: dict[str, list[PortfolioStepDto]] = defaultdict(list)
        for school in await self._schools.list_by_portfolio_ids(ids):
            schools[school.portfolio_id].append(school)
        for step in await self._steps.list_by_portfolio_ids(ids):
            steps[step.portfolio_id].append(step)
        return schools, steps

    async def _streak(self, profile_id: str) -> int:
        days = set(await self._activity.list_dates(profile_id))
        if not days:
            return 0
        today = utcnow().date()
        cursor = today if today in days else today - timedelta(days=1)
        if cursor not in days:
            return 0
        count = 0
        while cursor in days:
            count += 1
            cursor -= timedelta(days=1)
        return count

    def _card(
        self,
        portfolio: PortfolioDto,
        schools: list[PortfolioSchoolDto],
        steps: list[PortfolioStepDto],
    ) -> PortfolioCardDto:
        done = sum(1 for step in steps if step.status == "done")
        progress = [self._school_progress(portfolio, school, steps) for school in schools]
        deadlines = [item.deadline for item in progress if item.deadline is not None]
        today = utcnow().date()
        upcoming = [item for item in deadlines if item >= today]
        next_deadline = min(upcoming) if upcoming else (max(deadlines) if deadlines else None)
        return PortfolioCardDto(
            id=portfolio.id,
            name=portfolio.name,
            pathway=portfolio.pathway,
            entry_term=portfolio.entry_term,
            major_slug=portfolio.major_slug,
            cc_id=portfolio.cc_id,
            readiness_pct=_readiness(done, len(steps)),
            completed_count=done,
            total_count=len(steps),
            next_deadline=next_deadline,
            schools=progress,
        )

    def _school_progress(
        self,
        portfolio: PortfolioDto,
        membership: PortfolioSchoolDto,
        steps: list[PortfolioStepDto],
    ) -> SchoolProgressDto:
        school = school_by_id(membership.school_id)
        relevant = [
            step
            for step in steps
            if step.school_id is None or step.school_id == membership.school_id
        ]
        done = sum(1 for step in relevant if step.status == "done")
        total = len(relevant)
        pct = _readiness(done, total)
        if pct >= 100 and total > 0:
            status_key = "ready"
        elif pct >= 70:
            status_key = "almost_ready"
        elif pct > 0:
            status_key = "in_progress"
        else:
            status_key = "just_starting"
        if school is None:
            name = LocalizedTextDto(membership.school_id, membership.school_id)
            kind = "private"
            tag = False
            highlight = LocalizedTextDto("Match", "匹配")
        else:
            name = LocalizedTextDto(school["name"]["en"], school["name"]["zh_Hans"])
            kind = school["kind"]
            tag = school["tag_participates"]
            highlight = _pair(highlight_for(school, membership.tier))
        return SchoolProgressDto(
            id=membership.school_id,
            name=name,
            kind=kind,  # type: ignore[arg-type]
            tier=membership.tier,
            highlight=highlight,
            tag_participates=tag,
            deadline=self._deadline(portfolio.entry_term, membership.school_id),
            readiness_pct=pct,
            completed_count=done,
            total_count=total,
            status_key=status_key,  # type: ignore[arg-type]
            status=_pair(SCHOOL_STATUS_LABELS[status_key]),
        )

    def _deadline(self, entry_term: str, school_id: str) -> date | None:
        school = school_by_id(school_id)
        if school is None:
            return None
        try:
            app_year = _application_year(entry_term)
            entry_year = _entry_year(entry_term)
        except (ApplicationPlanError, ValueError, IndexError):
            return None
        year = app_year if school["kind"] in {"uc", "csu"} else entry_year
        return date(year, school["regular_month"], school["regular_day"])

    def _hero(self, steps: list[PortfolioStepDto], milestones: list[MilestoneDto], streak: int) -> HeroDto:
        done = sum(1 for step in steps if step.status == "done")
        total = len(steps)
        pct = _readiness(done, total)
        if done == 0:
            stage_key = "getting_started"
        elif pct < 50:
            stage_key = "making_progress"
        elif pct < 85:
            stage_key = "strong_momentum"
        else:
            stage_key = "ready_to_submit"
        reached = sum(1 for item in milestones if item.unlocked)
        return HeroDto(
            readiness_pct=pct,
            stage_key=stage_key,  # type: ignore[arg-type]
            stage=_pair(HERO_LABELS[stage_key]),
            steps_completed=done,
            steps_total=total,
            streak_days=streak,
            milestones_reached=reached,
            milestones_total=len(milestones),
        )

    def _quick_win(
        self,
        portfolios: list[PortfolioDto],
        schools: dict[str, list[PortfolioSchoolDto]],
        steps: dict[str, list[PortfolioStepDto]],
    ) -> QuickWinDto | None:
        names = {item.id: item.name for item in portfolios}
        open_steps = [
            step
            for portfolio in portfolios
            for step in steps[portfolio.id]
            if step.status != "done"
        ]
        if not open_steps:
            return None
        open_steps.sort(
            key=lambda step: (
                0 if step.status == "in_progress" else 1,
                step.minutes,
                0 if step.scope == "shared" else 1,
                step.due_date or date.max,
                step.sort_order,
            )
        )
        chosen = open_steps[0]
        school_count = len(schools[chosen.portfolio_id]) or 1
        moved = school_count if chosen.school_id is None else 1
        return QuickWinDto(
            step_id=chosen.id,
            portfolio_id=chosen.portfolio_id,
            portfolio_name=names[chosen.portfolio_id],
            title=chosen.title,
            tip=chosen.tip,
            minutes=chosen.minutes,
            schools_moved=moved,
            scope=chosen.scope,
            status=chosen.status,
            action="mark_done" if chosen.status == "in_progress" else "start",
        )

    def _milestones(
        self,
        portfolios: list[PortfolioDto],
        schools: dict[str, list[PortfolioSchoolDto]],
        steps: dict[str, list[PortfolioStepDto]],
    ) -> list[MilestoneDto]:
        transfer_steps = [
            step
            for portfolio in portfolios
            if portfolio.pathway == "ca_cc_transfer"
            for step in steps[portfolio.id]
            if step.stage == "academics" and step.scope == "shared"
        ]
        transfer_ready = bool(transfer_steps) and all(step.status == "done" for step in transfer_steps)
        tag_steps = [
            step
            for portfolio in portfolios
            for step in steps[portfolio.id]
            if (step.template_key or "").startswith("tag-")
        ]
        tag_ready = bool(tag_steps) and all(step.status == "done" for step in tag_steps)
        safety_schools: list[tuple[PortfolioDto, PortfolioSchoolDto]] = [
            (portfolio, school)
            for portfolio in portfolios
            for school in schools[portfolio.id]
            if school.tier == "safety"
        ]
        safety_ready = bool(safety_schools) and all(
            self._school_progress(portfolio, school, steps[portfolio.id]).readiness_pct >= 100
            for portfolio, school in safety_schools
        )
        submission_steps = [
            step
            for portfolio in portfolios
            for step in steps[portfolio.id]
            if step.scope == "submission" or step.stage == "submit"
        ]
        submitted = bool(submission_steps) and all(step.status == "done" for step in submission_steps)
        return [
            MilestoneDto(
                key="transfer_foundation",
                title=LocalizedTextDto("Transfer Foundation Complete", "转学基础已完成"),
                detail=LocalizedTextDto(
                    "Shared academic steps are complete across your transfer portfolios.",
                    "转学组合里的共用学业步骤都已完成。",
                )
                if transfer_ready
                else LocalizedTextDto(
                    "Finish 60 transferable units, Cal-GETC, and major preparation.",
                    "完成 60 个可转学分、Cal-GETC 和专业先修。",
                ),
                unlocked=transfer_ready,
            ),
            MilestoneDto(
                key="uc_tag",
                title=LocalizedTextDto("UC TAG Secured", "UC TAG 已锁定"),
                detail=LocalizedTextDto(
                    "Every TAG step in your portfolios is done.",
                    "组合里的每一项 TAG 步骤都已完成。",
                )
                if tag_ready
                else LocalizedTextDto(
                    "Submit TAG for each participating campus, such as UC Davis.",
                    "为参加 TAG 的校区提交申请，例如 UC Davis。",
                ),
                unlocked=tag_ready,
            ),
            MilestoneDto(
                key="safety_locked",
                title=LocalizedTextDto("Safety Schools Locked In", "保底校已锁定"),
                detail=LocalizedTextDto(
                    "Your safety schools are ready to submit.",
                    "保底校已经可以提交。",
                )
                if safety_ready
                else LocalizedTextDto(
                    "Finish the steps for each safety school.",
                    "完成每所保底校的步骤。",
                ),
                unlocked=safety_ready,
            ),
            MilestoneDto(
                key="applications_submitted",
                title=LocalizedTextDto("Applications Submitted", "申请已提交"),
                detail=LocalizedTextDto(
                    "Every submission step is done.",
                    "所有提交步骤都已完成。",
                )
                if submitted
                else LocalizedTextDto(
                    "Submit each application when its deadline arrives.",
                    "在截止日期前提交每一份申请。",
                ),
                unlocked=submitted,
            ),
        ]

    def _stages(self, steps: list[PortfolioStepDto]) -> list[StageProgressDto]:
        stages: list[StageProgressDto] = []
        current_assigned = False
        for key in STAGE_ORDER:
            grouped = [step for step in steps if step.stage == key]
            if not grouped:
                continue
            done = sum(1 for step in grouped if step.status == "done")
            complete = done == len(grouped)
            if complete:
                state = "complete"
            elif not current_assigned:
                state = "current"
                current_assigned = True
            else:
                state = "upcoming"
            stages.append(
                StageProgressDto(
                    key=key,
                    label=_pair(STAGE_LABELS[key]),
                    completed_count=done,
                    total_count=len(grouped),
                    state=state,  # type: ignore[arg-type]
                )
            )
        return stages

    def _step_view(self, step: PortfolioStepDto, schools: list[PortfolioSchoolDto]) -> StepViewDto:
        school_name = None
        if step.school_id is not None:
            record = school_by_id(step.school_id)
            if record is not None:
                school_name = LocalizedTextDto(record["name"]["en"], record["name"]["zh_Hans"])
        school_count = len(schools) if schools else 1
        moved = school_count if step.school_id is None else 1
        return StepViewDto(
            id=step.id,
            portfolio_id=step.portfolio_id,
            school_id=step.school_id,
            school_name=school_name,
            template_key=step.template_key,
            stage=step.stage,
            scope=step.scope,
            title=step.title,
            tip=step.tip,
            status=step.status,
            due_date=step.due_date,
            minutes=step.minutes,
            sort_order=step.sort_order,
            is_custom=step.is_custom,
            schools_moved=moved,
            source_label=step.source_label,
            source_url=step.source_url,
        )

    def _transfer_snapshot(
        self,
        transfer: HydratedPlanDto | None,
        portfolios: list[PortfolioDto],
    ) -> TransferSnapshotDto | None:
        has_transfer = any(item.pathway == "ca_cc_transfer" for item in portfolios)
        if transfer is None and not has_transfer:
            return None
        if transfer is None:
            cc_id = next((item.cc_id for item in portfolios if item.cc_id), None)
            return TransferSnapshotDto(
                present=False,
                href="/transfer",
                cc_id=cc_id,
                major_slug=next((item.major_slug for item in portfolios if item.pathway == "ca_cc_transfer"), None),
                transferable_units_completed=None,
                transferable_units_target=60,
                major_prep_completed=None,
                major_prep_total=None,
                cal_getc_completed=None,
                cal_getc_total=None,
            )
        metrics = transfer.metrics
        return TransferSnapshotDto(
            present=True,
            href="/transfer",
            cc_id=transfer.cc_id,
            major_slug=transfer.major_slug,
            transferable_units_completed=metrics.transferable_units_completed,
            transferable_units_target=metrics.transferable_units_target,
            major_prep_completed=metrics.major_prep_completed,
            major_prep_total=metrics.major_prep_total,
            cal_getc_completed=metrics.cal_getc_completed,
            cal_getc_total=metrics.cal_getc_total,
        )

    async def _seed_starters(self, *, profile_id: str, user_id: str | None) -> None:
        for index, starter in enumerate(STARTER_PORTFOLIOS):
            school_ids = starter["school_ids"]
            now = utcnow()
            portfolio = PortfolioDto(
                id=new_uuid(),
                profile_id=profile_id,
                user_id=user_id,
                name=LocalizedTextDto(str(starter["name_en"]), str(starter["name_zh"])),
                pathway=starter["pathway"],
                entry_term=str(starter["entry_term"]),
                major_slug=str(starter["major_slug"]),
                cc_id=starter["cc_id"] if isinstance(starter["cc_id"], str) else None,
                sort_order=index,
                created_at=now,
                updated_at=now,
            )
            saved = await self._portfolios.insert(portfolio)
            await self._schools.insert_many(self._school_rows(saved.id, school_ids))
            await self._steps.insert_many(self._generated_steps(saved, school_ids))

    async def _seed_groups(
        self,
        *,
        profile_id: str,
        user_id: str | None,
        pathway: str,
        entry_term: str,
        major_slug: str,
        cc_id: str | None,
        school_ids: list[str],
    ) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        for school_id in dict.fromkeys(school_ids):
            school = school_by_id(school_id)
            if school is None or pathway not in school["pathways"]:
                continue
            grouped[school["kind"]].append(school_id)
        order = 0
        for kind in ("uc", "private", "csu"):
            ids = grouped.get(kind, [])
            if not ids:
                continue
            name_en, name_zh = portfolio_names(kind, ids, pathway, major_slug)
            now = utcnow()
            portfolio = PortfolioDto(
                id=new_uuid(),
                profile_id=profile_id,
                user_id=user_id,
                name=LocalizedTextDto(name_en, name_zh),
                pathway=pathway,  # type: ignore[arg-type]
                entry_term=entry_term,
                major_slug=major_slug,
                cc_id=cc_id if pathway == "ca_cc_transfer" else None,
                sort_order=order,
                created_at=now,
                updated_at=now,
            )
            saved = await self._portfolios.insert(portfolio)
            await self._schools.insert_many(self._school_rows(saved.id, ids))
            await self._steps.insert_many(self._generated_steps(saved, ids))
            order += 1

    async def _seed_from_student(
        self,
        *,
        profile_id: str,
        user_id: str | None,
        student: StudentProfile,
    ) -> None:
        major_slug = student.intendedMajor if major_by_slug(student.intendedMajor) else "computer-science"
        entry_term = "Fall 2028" if "Fall 2028" in ENTRY_TERMS else ENTRY_TERMS[0]
        preferred: Pathway
        if isinstance(student, CcTransferProfile):
            preferred = "ca_cc_transfer"
            cc_id = student.collegeId or "de-anza"
        else:
            preferred = "direct_undergrad"
            cc_id = None
        buckets: dict[tuple[str, Pathway], list[str]] = defaultdict(list)
        for school_id in dict.fromkeys(student.targetSchoolIds):
            school = school_by_id(school_id)
            if school is None:
                continue
            pathway = preferred if preferred in school["pathways"] else school["pathways"][0]
            buckets[(school["kind"], pathway)].append(school_id)
        order = 0
        for (kind, pathway), ids in buckets.items():
            name_en, name_zh = portfolio_names(kind, ids, pathway, major_slug)
            now = utcnow()
            portfolio = PortfolioDto(
                id=new_uuid(),
                profile_id=profile_id,
                user_id=user_id,
                name=LocalizedTextDto(name_en, name_zh),
                pathway=pathway,
                entry_term=entry_term,
                major_slug=major_slug,
                cc_id=cc_id if pathway == "ca_cc_transfer" else None,
                sort_order=order,
                created_at=now,
                updated_at=now,
            )
            saved = await self._portfolios.insert(portfolio)
            await self._schools.insert_many(self._school_rows(saved.id, ids))
            await self._steps.insert_many(self._generated_steps(saved, ids))
            order += 1
        if order == 0:
            await self._seed_starters(profile_id=profile_id, user_id=user_id)

    def _profile_has_real_targets(self, student: StudentProfile) -> bool:
        ids = [school_id for school_id in student.targetSchoolIds if school_by_id(school_id) is not None]
        if not ids:
            return False
        if isinstance(student, UndergradProfile):
            placeholder = (
                student.gpa == 0
                and student.annualBudgetUsd == 0
                and ids == ["uc-berkeley"]
                and student.intendedMajor == "computer-science"
            )
            return not placeholder
        return not (
            student.gpa == 0
            and student.completedUnits == 0
            and not student.completedCourseCodes
            and len(ids) <= 1
        )

    def _validate_setup(
        self,
        *,
        pathway: str,
        entry_term: str,
        major_slug: str,
        school_ids: list[str],
        cc_id: str | None,
    ) -> None:
        if entry_term not in ENTRY_TERMS:
            raise PortfolioError(400, "Unknown entry term")
        if major_by_slug(major_slug) is None:
            raise PortfolioError(400, "Unknown major")
        unique = list(dict.fromkeys(school_ids))
        if not unique or len(unique) > 8:
            raise PortfolioError(400, "Choose 1 to 8 schools")
        for school_id in unique:
            school = school_by_id(school_id)
            if school is None or pathway not in school["pathways"]:
                raise PortfolioError(400, "Unknown school for this pathway")
        if pathway == "ca_cc_transfer":
            if not cc_id or college_by_id(cc_id) is None:
                raise PortfolioError(400, "A community college is required for CA CC transfer")
        elif cc_id:
            raise PortfolioError(400, "Community college applies only to CA CC transfer")

    def _school_rows(self, portfolio_id: str, school_ids: list[str]) -> list[PortfolioSchoolDto]:
        rows: list[PortfolioSchoolDto] = []
        for index, school_id in enumerate(school_ids):
            school = school_by_id(school_id)
            if school is None:
                continue
            rows.append(
                PortfolioSchoolDto(
                    id=new_uuid(),
                    portfolio_id=portfolio_id,
                    school_id=school_id,
                    tier=tier_for(school),
                    sort_order=index,
                )
            )
        return rows

    def _generated_steps(self, portfolio: PortfolioDto, school_ids: list[str]) -> list[PortfolioStepDto]:
        now = utcnow()
        synthetic = ApplicationPlanDto(
            id=portfolio.id,
            profile_id=portfolio.profile_id,
            user_id=portfolio.user_id,
            pathway=portfolio.pathway,
            entry_term=portfolio.entry_term,
            major_slug=portfolio.major_slug,
            target_school_ids=list(school_ids),
            cc_id=portfolio.cc_id,
            created_at=now,
            updated_at=now,
        )
        tasks = [
            task
            for task in self._plans.generate_deadline_backed_tasks(synthetic)
            if not skip_template(task.template_key)
        ]
        steps = [self._step_from_task(portfolio.id, task, index) for index, task in enumerate(tasks)]
        steps.extend(self._extra_steps(portfolio, school_ids, len(steps)))
        return steps

    def _step_from_task(self, portfolio_id: str, task: ApplicationPlanTaskDto, order: int) -> PortfolioStepDto:
        stage, scope = classify(task.template_key, task.school_id)
        source_label = task.citation.source_name if task.citation is not None else None
        source_url = task.citation.source_url if task.citation is not None else None
        return PortfolioStepDto(
            id=new_uuid(),
            portfolio_id=portfolio_id,
            school_id=task.school_id,
            template_key=task.template_key,
            stage=stage,
            scope=scope,
            title=LocalizedTextDto(task.title.en, task.title.zh_hans),
            tip=LocalizedTextDto(task.description.en, task.description.zh_hans),
            status="todo",
            due_date=task.due_date,
            minutes=minutes_for(task.template_key),
            sort_order=order,
            is_custom=False,
            source_label=source_label,
            source_url=source_url,
            created_at=task.created_at,
            updated_at=task.updated_at,
        )

    def _extra_steps(
        self,
        portfolio: PortfolioDto,
        school_ids: list[str],
        start: int,
    ) -> list[PortfolioStepDto]:
        now = utcnow()
        extras: list[PortfolioStepDto] = []
        order = start
        for school_id in school_ids:
            school = school_by_id(school_id)
            if school is None:
                continue
            citation = citation_from_catalog(school["citation"])
            if (
                school_id == "uc-berkeley"
                and portfolio.pathway == "ca_cc_transfer"
                and portfolio.major_slug == "computer-science"
            ):
                extras.append(
                    self._manual_step(
                        portfolio_id=portfolio.id,
                        school_id=school_id,
                        template_key="berkeley-cs-sequence",
                        stage="academics",
                        scope="school",
                        title=LocalizedTextDto(
                            "Check Berkeley CS 61A, 61B, and 61C equivalents",
                            "核对付克利 CS 61A、61B、61C 对应课程",
                        ),
                        tip=LocalizedTextDto(
                            "Confirm the ASSIST articulation for Berkeley's lower-division CS sequence before you apply.",
                            "申请前在 ASSIST 确认伯克利低年级 CS 序列的课程对应。",
                        ),
                        minutes=20,
                        order=order,
                        source_label=citation.source_name,
                        source_url=citation.source_url,
                        now=now,
                    )
                )
                order += 1
            if school["kind"] == "private":
                extras.append(
                    self._manual_step(
                        portfolio_id=portfolio.id,
                        school_id=school_id,
                        template_key=f"supplement-{school_id}",
                        stage="specifics",
                        scope="school",
                        title=LocalizedTextDto(
                            f"Draft {school['name']['en']} supplemental essays",
                            f"起草{school['name']['zh_Hans']}补充文书",
                        ),
                        tip=LocalizedTextDto(
                            "Write the short answers this campus asks for in addition to the main essay.",
                            "除主文书外，完成该校要求的补充短文。",
                        ),
                        minutes=40,
                        order=order,
                        source_label=citation.source_name,
                        source_url=citation.source_url,
                        now=now,
                    )
                )
                order += 1
        return extras

    def _manual_step(
        self,
        *,
        portfolio_id: str,
        school_id: str | None,
        template_key: str,
        stage: Stage,
        scope: Scope,
        title: LocalizedTextDto,
        tip: LocalizedTextDto,
        minutes: int,
        order: int,
        source_label: str | None,
        source_url: str | None,
        now: object,
    ) -> PortfolioStepDto:
        from datetime import datetime

        moment = now if isinstance(now, datetime) else utcnow()
        return PortfolioStepDto(
            id=new_uuid(),
            portfolio_id=portfolio_id,
            school_id=school_id,
            template_key=template_key,
            stage=stage,
            scope=scope,
            title=title,
            tip=tip,
            status="todo",
            due_date=None,
            minutes=minutes,
            sort_order=order,
            is_custom=False,
            source_label=source_label,
            source_url=source_url,
            created_at=moment,
            updated_at=moment,
        )

    async def _insert_missing_steps(self, portfolio: PortfolioDto, school_ids: list[str]) -> None:
        existing = await self._steps.list_by_portfolio_ids([portfolio.id])
        have = {step.template_key for step in existing if step.template_key}
        missing = [step for step in self._generated_steps(portfolio, school_ids) if step.template_key not in have]
        if missing:
            await self._steps.insert_many(missing)

    def _portfolio_kind(self, schools: list[PortfolioSchoolDto]) -> str | None:
        kinds = set()
        for school in schools:
            record = school_by_id(school.school_id)
            if record is not None:
                kinds.add(record["kind"])
        if len(kinds) == 1:
            return next(iter(kinds))
        return None

    def empty_dashboard(self, profile_id: str | None) -> PortfolioDashboardDto:
        return PortfolioDashboardDto(
            profile_id=profile_id,
            has_portfolios=False,
            hero=self._hero([], self._milestones([], {}, {}), 0),
            quick_win=None,
            portfolios=[],
            milestones=self._milestones([], {}, {}),
            transfer=None,
            options=self._plans.list_plan_options(),
        )

    def mutation(
        self,
        dashboard: PortfolioDashboardDto,
        *,
        workspace: WorkspaceDto | None = None,
        notice: str | None = None,
        notice_name: LocalizedTextDto | None = None,
        unlocked: list[str] | None = None,
    ) -> PortfolioMutationDto:
        return PortfolioMutationDto(
            dashboard=dashboard,
            workspace=workspace,
            notice=notice,  # type: ignore[arg-type]
            notice_name=notice_name,
            unlocked_milestone_keys=unlocked or [],
        )
