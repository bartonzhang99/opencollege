from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.application_plan.dtos.plan import ApplicationPlanDto
from src.modules.application_plan.service import ApplicationPlanService
from src.modules.auth.dtos.user import UserDto
from src.modules.portfolios.dtos.portfolio import PortfolioDto
from src.modules.portfolios.errors import PortfolioError
from src.modules.portfolios.mappers import portfolio as portfolio_mapper
from src.modules.portfolios.requests.portfolio import (
    AddPortfolioSchoolRequest,
    AddSchoolToPortfolioRequest,
    CreatePortfolioRequest,
    CreatePortfolioStepRequest,
    RenamePortfolioRequest,
    UpdatePortfolioStepRequest,
)
from src.modules.portfolios.responses.portfolio import (
    PortfolioDashboardResponse,
    PortfolioMutationResponse,
    PortfolioWorkspaceResponse,
)
from src.modules.portfolios.service import PortfolioService
from src.modules.transfer_tracker.dtos.plan import HydratedPlanDto
from src.modules.transfer_tracker.service import TransferTrackerService
from src.schemas.api import EnglishNone, StudentProfile, UndergradProfile
from src.services.profile import ProfileError, ProfileService


class PortfolioOrchestrator:
    def __init__(
        self,
        session: AsyncSession,
        portfolios: PortfolioService,
        profiles: ProfileService,
        plans: ApplicationPlanService,
        tracker: TransferTrackerService,
    ) -> None:
        self._session = session
        self._portfolios = portfolios
        self._profiles = profiles
        self._plans = plans
        self._tracker = tracker

    async def load_dashboard(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        bootstrap: bool,
    ) -> PortfolioDashboardResponse:
        try:
            resolved = await self._resolve_profile_id(
                user=user,
                profile_id=profile_id,
                create=bootstrap,
            )
            portfolios = await self._load_owned(user=user, profile_id=resolved)
            student = await self._student(resolved, user) if resolved else None
            plan = await self._plan(resolved, user) if resolved else None
            if bootstrap and resolved and not portfolios:
                portfolios = await self._portfolios.ensure_seeded(
                    profile_id=resolved,
                    user_id=user.id if user is not None else None,
                    plan=plan,
                    student=student,
                )
            transfer = await self._transfer(resolved) if resolved else None
            if portfolios and transfer is not None:
                await self._portfolios.sync_transfer(portfolios, transfer)
            await self._session.commit()
        except (PortfolioError, ProfileError):
            await self._session.rollback()
            raise
        if resolved is None:
            return portfolio_mapper.dashboard_to_response(self._portfolios.empty_dashboard(None))
        fresh = await self._portfolios.list_for_profile(resolved)
        dashboard = await self._portfolios.build_dashboard(
            profile_id=resolved,
            portfolios=fresh,
            transfer=transfer,
        )
        return portfolio_mapper.dashboard_to_response(dashboard)

    async def load_workspace(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        portfolio_id: str,
    ) -> PortfolioWorkspaceResponse:
        portfolio, portfolios, transfer = await self._context(user=user, profile_id=profile_id, portfolio_id=portfolio_id)
        workspace = await self._portfolios.build_workspace(
            portfolio,
            transfer=transfer,
            all_portfolios=portfolios,
        )
        return portfolio_mapper.workspace_to_response(workspace)

    async def create_portfolio(
        self,
        *,
        user: UserDto | None,
        request: CreatePortfolioRequest,
    ) -> PortfolioMutationResponse:
        try:
            profile_id = await self._resolve_profile_id(user=user, profile_id=request.profile_id, create=True)
            if profile_id is None:
                raise PortfolioError(400, "A profile is required to save a portfolio")
            before = await self._milestone_keys(profile_id)
            await self._portfolios.create_portfolio(
                profile_id=profile_id,
                user_id=user.id if user is not None else None,
                request=request,
            )
            await self._session.commit()
        except (PortfolioError, ProfileError):
            await self._session.rollback()
            raise
        return await self._mutation(profile_id, before_keys=before)

    async def rename_portfolio(
        self,
        *,
        user: UserDto | None,
        portfolio_id: str,
        request: RenamePortfolioRequest,
    ) -> PortfolioMutationResponse:
        try:
            portfolio, _, _ = await self._context(
                user=user,
                profile_id=request.profile_id,
                portfolio_id=portfolio_id,
            )
            before = await self._milestone_keys(portfolio.profile_id)
            await self._portfolios.rename_portfolio(
                portfolio,
                user_id=user.id if user is not None else None,
                name=request.name,
            )
            await self._session.commit()
            profile_id = portfolio.profile_id
        except (PortfolioError, ProfileError):
            await self._session.rollback()
            raise
        return await self._mutation(profile_id, before_keys=before, focus_id=portfolio_id)

    async def delete_portfolio(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        portfolio_id: str,
    ) -> PortfolioMutationResponse:
        try:
            portfolio, _, _ = await self._context(user=user, profile_id=profile_id, portfolio_id=portfolio_id)
            before = await self._milestone_keys(portfolio.profile_id)
            await self._portfolios.delete_portfolio(
                portfolio,
                user_id=user.id if user is not None else None,
            )
            await self._session.commit()
            owner = portfolio.profile_id
        except (PortfolioError, ProfileError):
            await self._session.rollback()
            raise
        return await self._mutation(owner, before_keys=before)

    async def add_portfolio_school(
        self,
        *,
        user: UserDto | None,
        portfolio_id: str,
        request: AddPortfolioSchoolRequest,
    ) -> PortfolioMutationResponse:
        try:
            portfolio, _, _ = await self._context(
                user=user,
                profile_id=request.profile_id,
                portfolio_id=portfolio_id,
            )
            before = await self._milestone_keys(portfolio.profile_id)
            await self._portfolios.add_school(
                portfolio,
                user_id=user.id if user is not None else None,
                school_id=request.school_id,
            )
            await self._session.commit()
        except (PortfolioError, ProfileError):
            await self._session.rollback()
            raise
        return await self._mutation(portfolio.profile_id, before_keys=before, focus_id=portfolio_id)

    async def remove_portfolio_school(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        portfolio_id: str,
        school_id: str,
    ) -> PortfolioMutationResponse:
        try:
            portfolio, _, _ = await self._context(user=user, profile_id=profile_id, portfolio_id=portfolio_id)
            before = await self._milestone_keys(portfolio.profile_id)
            await self._portfolios.remove_school(
                portfolio,
                user_id=user.id if user is not None else None,
                school_id=school_id,
            )
            await self._session.commit()
        except (PortfolioError, ProfileError):
            await self._session.rollback()
            raise
        return await self._mutation(portfolio.profile_id, before_keys=before, focus_id=portfolio_id)

    async def add_school_from_explore(
        self,
        *,
        user: UserDto | None,
        request: AddSchoolToPortfolioRequest,
    ) -> PortfolioMutationResponse:
        try:
            profile_id = await self._resolve_profile_id(user=user, profile_id=request.profile_id, create=True)
            if profile_id is None:
                raise PortfolioError(400, "A profile is required to save a portfolio")
            portfolios = await self._load_owned(user=user, profile_id=profile_id)
            if not portfolios:
                student = await self._student(profile_id, user)
                plan = await self._plan(profile_id, user)
                portfolios = await self._portfolios.ensure_seeded(
                    profile_id=profile_id,
                    user_id=user.id if user is not None else None,
                    plan=plan,
                    student=student,
                )
            before = await self._milestone_keys(profile_id)
            target, already = await self._portfolios.add_school_anywhere(
                profile_id=profile_id,
                user_id=user.id if user is not None else None,
                school_id=request.school_id,
                portfolio_id=request.portfolio_id,
                portfolios=portfolios,
            )
            await self._session.commit()
        except (PortfolioError, ProfileError):
            await self._session.rollback()
            raise
        return await self._mutation(
            profile_id,
            before_keys=before,
            focus_id=target.id,
            notice="already_present" if already else "added",
            notice_name=target.name,
        )

    async def update_step(
        self,
        *,
        user: UserDto | None,
        portfolio_id: str,
        step_id: str,
        request: UpdatePortfolioStepRequest,
    ) -> PortfolioMutationResponse:
        try:
            portfolio, _, _ = await self._context(
                user=user,
                profile_id=request.profile_id,
                portfolio_id=portfolio_id,
            )
            before = await self._milestone_keys(portfolio.profile_id)
            await self._portfolios.update_step(
                portfolio,
                user_id=user.id if user is not None else None,
                step_id=step_id,
                request=request,
            )
            await self._session.commit()
        except (PortfolioError, ProfileError):
            await self._session.rollback()
            raise
        return await self._mutation(portfolio.profile_id, before_keys=before, focus_id=portfolio_id)

    async def add_step(
        self,
        *,
        user: UserDto | None,
        portfolio_id: str,
        request: CreatePortfolioStepRequest,
    ) -> PortfolioMutationResponse:
        try:
            portfolio, _, _ = await self._context(
                user=user,
                profile_id=request.profile_id,
                portfolio_id=portfolio_id,
            )
            before = await self._milestone_keys(portfolio.profile_id)
            await self._portfolios.add_custom_step(
                portfolio,
                user_id=user.id if user is not None else None,
                request=request,
            )
            await self._session.commit()
        except (PortfolioError, ProfileError):
            await self._session.rollback()
            raise
        return await self._mutation(portfolio.profile_id, before_keys=before, focus_id=portfolio_id)

    async def delete_step(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        portfolio_id: str,
        step_id: str,
    ) -> PortfolioMutationResponse:
        try:
            portfolio, _, _ = await self._context(user=user, profile_id=profile_id, portfolio_id=portfolio_id)
            before = await self._milestone_keys(portfolio.profile_id)
            await self._portfolios.delete_step(
                portfolio,
                user_id=user.id if user is not None else None,
                step_id=step_id,
            )
            await self._session.commit()
        except (PortfolioError, ProfileError):
            await self._session.rollback()
            raise
        return await self._mutation(portfolio.profile_id, before_keys=before, focus_id=portfolio_id)

    async def _context(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        portfolio_id: str,
    ) -> tuple[PortfolioDto, list[PortfolioDto], HydratedPlanDto | None]:
        resolved = await self._resolve_profile_id(user=user, profile_id=profile_id, create=False)
        portfolios = await self._load_owned(user=user, profile_id=resolved)
        portfolio = next((item for item in portfolios if item.id == portfolio_id), None)
        if portfolio is None and user is not None:
            owned = await self._portfolios.list_for_user(user.id)
            portfolio = next((item for item in owned if item.id == portfolio_id), None)
            if portfolio is not None:
                portfolios = owned
        if portfolio is None:
            raise PortfolioError(404, "Portfolio not found")
        self._portfolios.assert_writable(portfolio, user.id if user is not None else None)
        transfer = await self._transfer(portfolio.profile_id)
        if transfer is not None:
            await self._portfolios.sync_transfer(portfolios, transfer)
            await self._session.commit()
        return portfolio, portfolios, transfer

    async def _mutation(
        self,
        profile_id: str,
        *,
        before_keys: set[str],
        focus_id: str | None = None,
        notice: str | None = None,
        notice_name: object | None = None,
    ) -> PortfolioMutationResponse:
        portfolios = await self._portfolios.list_for_profile(profile_id)
        transfer = await self._transfer(profile_id)
        dashboard = await self._portfolios.build_dashboard(
            profile_id=profile_id,
            portfolios=portfolios,
            transfer=transfer,
        )
        focus = next((item for item in portfolios if item.id == focus_id), None)
        workspace = None
        if focus is not None:
            workspace = await self._portfolios.build_workspace(
                focus,
                transfer=transfer,
                all_portfolios=portfolios,
            )
        unlocked = sorted(self._portfolios.unlocked_keys(dashboard.milestones) - before_keys)
        return portfolio_mapper.mutation_to_response(
            self._portfolios.mutation(
                dashboard,
                workspace=workspace,
                notice=notice,
                notice_name=notice_name if notice_name is not None else None,  # type: ignore[arg-type]
                unlocked=unlocked,
            )
        )

    async def _milestone_keys(self, profile_id: str) -> set[str]:
        portfolios = await self._portfolios.list_for_profile(profile_id)
        transfer = await self._transfer(profile_id)
        dashboard = await self._portfolios.build_dashboard(
            profile_id=profile_id,
            portfolios=portfolios,
            transfer=transfer,
        )
        return self._portfolios.unlocked_keys(dashboard.milestones)

    async def _load_owned(self, *, user: UserDto | None, profile_id: str | None) -> list[PortfolioDto]:
        portfolios: list[PortfolioDto] = []
        if profile_id:
            portfolios = await self._portfolios.list_for_profile(profile_id)
            if portfolios and user is not None:
                await self._portfolios.attach_to_user(profile_id, user.id)
                portfolios = await self._portfolios.list_for_profile(profile_id)
        if not portfolios and user is not None:
            portfolios = await self._portfolios.list_for_user(user.id)
        return portfolios

    async def _plan(self, profile_id: str, user: UserDto | None) -> ApplicationPlanDto | None:
        saved = await self._plans.find_plan_by_profile_id(profile_id)
        if saved is None and user is not None:
            saved = await self._plans.find_plan_by_user_id(user.id)
        return saved

    async def _student(self, profile_id: str, user: UserDto | None) -> StudentProfile | None:
        try:
            saved = await self._profiles.get(profile_id, user=user)
        except ProfileError:
            return None
        return saved.profile

    async def _transfer(self, profile_id: str) -> HydratedPlanDto | None:
        saved = await self._tracker.find_plan_by_profile_id(profile_id)
        if saved is None:
            return None
        return self._tracker.hydrate_plan(
            profile_id=saved.profile_id,
            cc_id=saved.cc_id,
            major_slug=saved.major_slug,
            target_school_ids=saved.target_school_ids,
            current_gpa=saved.current_gpa,
            completed_transferable_units=saved.completed_transferable_units,
            english_completed_count=saved.english_completed_count,
            math_completed=saved.math_completed,
            course_statuses=saved.course_statuses,
            cal_getc_statuses=saved.cal_getc_statuses,
        )

    async def _resolve_profile_id(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        create: bool,
    ) -> str | None:
        if user is not None:
            linked = await self._profiles.find_latest_profile_id(user.id)
            if linked:
                if profile_id and profile_id != linked:
                    try:
                        claimed = await self._profiles.get(profile_id, user=user)
                        return claimed.id
                    except ProfileError:
                        return linked
                return linked
        if profile_id:
            try:
                existing = await self._profiles.get(profile_id, user=user)
                return existing.id
            except ProfileError as error:
                if error.status_code in {401, 403}:
                    raise PortfolioError(error.status_code, error.detail) from error
                if not create:
                    return None
        if not create:
            return profile_id
        try:
            saved = await self._profiles.ensure_profile(
                self._placeholder_profile(),
                user=user,
                profile_id=profile_id,
            )
        except ProfileError as error:
            raise PortfolioError(error.status_code, error.detail) from error
        return saved.id

    def _placeholder_profile(self) -> UndergradProfile:
        return UndergradProfile(
            track="undergrad",
            currentGrade=12,
            gpa=0.0,
            intendedMajor="computer-science",
            english=EnglishNone(kind="none"),
            annualBudgetUsd=0,
            targetSchoolIds=["uc-berkeley"],
        )
