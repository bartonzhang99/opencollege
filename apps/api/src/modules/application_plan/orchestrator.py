from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.application_plan.errors import ApplicationPlanError
from src.modules.application_plan.mappers import plan as plan_mapper
from src.modules.application_plan.requests.plan import (
    CreateApplicationPlanTaskRequest,
    SetupApplicationPlanRequest,
    UpdateApplicationPlanTaskRequest,
)
from src.modules.application_plan.responses.plan import ApplicationPlanResponse
from src.modules.application_plan.service import ApplicationPlanService
from src.modules.auth.dtos.user import UserDto
from src.modules.transfer_tracker.dtos.plan import HydratedPlanDto
from src.modules.transfer_tracker.service import TransferTrackerService
from src.schemas.api import CcTransferProfile, EnglishNone, UndergradProfile
from src.services.profile import ProfileError, ProfileService


class ApplicationPlanOrchestrator:
    def __init__(
        self,
        session: AsyncSession,
        plans: ApplicationPlanService,
        profiles: ProfileService,
        tracker: TransferTrackerService,
    ) -> None:
        self._session = session
        self._plans = plans
        self._profiles = profiles
        self._tracker = tracker

    async def load_application_plan(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
    ) -> ApplicationPlanResponse:
        resolved_profile_id = await self._resolve_profile_id(
            user=user,
            profile_id=profile_id,
            create=False,
        )
        saved = None
        if resolved_profile_id:
            saved = await self._plans.find_plan_by_profile_id(resolved_profile_id)
            if saved is not None and user is not None:
                saved = await self._plans.attach_plan_to_user(resolved_profile_id, user.id)
                await self._session.commit()
        if saved is None and user is not None:
            saved = await self._plans.find_plan_by_user_id(user.id)
            if saved is not None:
                resolved_profile_id = saved.profile_id
        if saved is None:
            return plan_mapper.to_response(self._plans.empty_plan(resolved_profile_id))
        transfer_plan = await self._load_transfer_summary(saved.profile_id, saved.pathway)
        hydrated = await self._plans.hydrate_application_plan(saved, transfer_plan=transfer_plan)
        return plan_mapper.to_response(hydrated)

    async def setup_application_plan_and_generate_tasks(
        self,
        *,
        user: UserDto | None,
        request: SetupApplicationPlanRequest,
    ) -> ApplicationPlanResponse:
        try:
            profile_id = await self._resolve_profile_id(
                user=user,
                profile_id=request.profile_id,
                create=True,
                request=request,
            )
            if profile_id is None:
                raise ApplicationPlanError(400, "A profile_id is required to save an application plan")
            saved = await self._plans.setup_application_plan(
                profile_id=profile_id,
                user_id=user.id if user is not None else None,
                request=request,
            )
            await self._session.commit()
        except (ApplicationPlanError, ProfileError):
            await self._session.rollback()
            raise
        transfer_plan = await self._load_transfer_summary(saved.profile_id, saved.pathway)
        hydrated = await self._plans.hydrate_application_plan(saved, transfer_plan=transfer_plan)
        return plan_mapper.to_response(hydrated)

    async def update_application_plan_task(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        task_id: str,
        request: UpdateApplicationPlanTaskRequest,
    ) -> ApplicationPlanResponse:
        try:
            plan = await self._require_writable_plan(user=user, profile_id=profile_id or request.profile_id)
            await self._plans.update_plan_task(
                plan=plan,
                task_id=task_id,
                user_id=user.id if user is not None else None,
                request=request,
            )
            await self._session.commit()
        except (ApplicationPlanError, ProfileError):
            await self._session.rollback()
            raise
        transfer_plan = await self._load_transfer_summary(plan.profile_id, plan.pathway)
        hydrated = await self._plans.hydrate_application_plan(plan, transfer_plan=transfer_plan)
        return plan_mapper.to_response(hydrated)

    async def add_custom_application_plan_task(
        self,
        *,
        user: UserDto | None,
        request: CreateApplicationPlanTaskRequest,
    ) -> ApplicationPlanResponse:
        try:
            plan = await self._require_writable_plan(user=user, profile_id=request.profile_id)
            await self._plans.add_custom_task(
                plan=plan,
                user_id=user.id if user is not None else None,
                request=request,
            )
            await self._session.commit()
        except (ApplicationPlanError, ProfileError):
            await self._session.rollback()
            raise
        transfer_plan = await self._load_transfer_summary(plan.profile_id, plan.pathway)
        hydrated = await self._plans.hydrate_application_plan(plan, transfer_plan=transfer_plan)
        return plan_mapper.to_response(hydrated)

    async def delete_application_plan_task(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        task_id: str,
    ) -> ApplicationPlanResponse:
        try:
            plan = await self._require_writable_plan(user=user, profile_id=profile_id)
            await self._plans.delete_plan_task(
                plan=plan,
                task_id=task_id,
                user_id=user.id if user is not None else None,
            )
            await self._session.commit()
        except (ApplicationPlanError, ProfileError):
            await self._session.rollback()
            raise
        transfer_plan = await self._load_transfer_summary(plan.profile_id, plan.pathway)
        hydrated = await self._plans.hydrate_application_plan(plan, transfer_plan=transfer_plan)
        return plan_mapper.to_response(hydrated)

    async def _require_writable_plan(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
    ):
        resolved = await self._resolve_profile_id(user=user, profile_id=profile_id, create=False)
        plan = None
        if resolved:
            plan = await self._plans.find_plan_by_profile_id(resolved)
            if plan is not None and user is not None:
                plan = await self._plans.attach_plan_to_user(resolved, user.id)
        if plan is None and user is not None:
            plan = await self._plans.find_plan_by_user_id(user.id)
        if plan is None:
            raise ApplicationPlanError(404, "Application plan not found")
        return plan

    async def _load_transfer_summary(
        self,
        profile_id: str,
        pathway: str,
    ) -> HydratedPlanDto | None:
        if pathway != "ca_cc_transfer":
            return None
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
        request: SetupApplicationPlanRequest | None = None,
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
                if error.status_code == 403:
                    raise ApplicationPlanError(403, error.detail) from error
                if error.status_code == 401:
                    raise ApplicationPlanError(401, error.detail) from error
                if not create:
                    return profile_id
        if not create:
            return profile_id
        profile = self._profile_from_setup(request)
        try:
            saved_profile = await self._profiles.ensure_profile(
                profile,
                user=user,
                profile_id=profile_id,
            )
        except ProfileError as error:
            raise ApplicationPlanError(error.status_code, error.detail) from error
        return saved_profile.id

    def _profile_from_setup(self, request: SetupApplicationPlanRequest | None):
        if request is None:
            return UndergradProfile(
                track="undergrad",
                currentGrade=12,
                gpa=0.0,
                intendedMajor="computer-science",
                english=EnglishNone(kind="none"),
                annualBudgetUsd=0,
                targetSchoolIds=["uc-berkeley"],
            )
        if request.pathway == "ca_cc_transfer":
            return CcTransferProfile(
                track="cc_transfer",
                collegeId=request.cc_id or "de-anza",
                gpa=0.0,
                majorGpa=0.0,
                completedUnits=0.0,
                completedCourseCodes=[],
                intendedMajor=request.major_slug,
                targetSchoolIds=request.target_school_ids,
            )
        return UndergradProfile(
            track="undergrad",
            currentGrade=12,
            gpa=0.0,
            intendedMajor=request.major_slug,
            english=EnglishNone(kind="none"),
            annualBudgetUsd=0,
            targetSchoolIds=request.target_school_ids,
        )
