from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.dtos.user import UserDto
from src.modules.transfer_tracker.dtos.plan import HydratedPlanDto
from src.modules.transfer_tracker.errors import TransferTrackerError
from src.modules.transfer_tracker.mappers import plan as plan_mapper
from src.modules.transfer_tracker.requests.progress import SaveTransferProgressRequest
from src.modules.transfer_tracker.responses.plan import HydratedPlanResponse, TransferTrackerOptionsResponse
from src.modules.transfer_tracker.service import TransferTrackerService
from src.schemas.api import CcTransferProfile
from src.services.profile import ProfileError, ProfileService


class TransferTrackerOrchestrator:
    def __init__(
        self,
        session: AsyncSession,
        tracker: TransferTrackerService,
        profiles: ProfileService,
    ) -> None:
        self._session = session
        self._tracker = tracker
        self._profiles = profiles

    def list_transfer_tracker_options(self) -> TransferTrackerOptionsResponse:
        return self._tracker.list_transfer_tracker_options()

    async def load_transfer_progress_plan(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        cc_id: str | None,
        major_slug: str | None,
        target_school_ids: list[str] | None,
    ) -> HydratedPlanResponse:
        resolved_profile_id = await self._profiles.find_accessible_profile_id(
            user=user,
            profile_id=profile_id,
        )
        saved = None
        if resolved_profile_id:
            saved = await self._tracker.find_plan_by_profile_id(resolved_profile_id)
            if saved is not None and user is not None:
                saved = await self._tracker.attach_plan_to_user(resolved_profile_id, user.id)
                await self._session.commit()
        if saved is None and user is not None:
            saved = await self._tracker.find_plan_by_user_id(user.id)
            if saved is not None:
                resolved_profile_id = saved.profile_id

        defaults = self._tracker.default_plan_fields()
        hydrated = self._tracker.hydrate_plan(
            profile_id=resolved_profile_id,
            cc_id=cc_id or (saved.cc_id if saved is not None else str(defaults["cc_id"])),
            major_slug=major_slug or (saved.major_slug if saved is not None else str(defaults["major_slug"])),
            target_school_ids=target_school_ids
            or (saved.target_school_ids if saved is not None else list(defaults["target_school_ids"])),  # type: ignore[arg-type]
            current_gpa=saved.current_gpa if saved is not None else 0.0,
            completed_transferable_units=saved.completed_transferable_units if saved is not None else 0.0,
            english_completed_count=saved.english_completed_count if saved is not None else 0,
            math_completed=saved.math_completed if saved is not None else False,
            course_statuses=saved.course_statuses if saved is not None else {},
            cal_getc_statuses=saved.cal_getc_statuses if saved is not None else {},
        )
        return plan_mapper.to_response(hydrated)

    async def save_transfer_progress_and_evaluate(
        self,
        *,
        user: UserDto | None,
        request: SaveTransferProgressRequest,
    ) -> HydratedPlanResponse:
        try:
            profile_id = await self._profiles.resolve_or_create_profile_id(
                user=user,
                profile_id=request.profile_id,
                new_profile=lambda: self._profile_from_progress(request),
            )
            saved = await self._tracker.save_transfer_progress(
                profile_id=profile_id,
                user_id=user.id if user is not None else None,
                request=request,
            )
            await self._session.commit()
        except (TransferTrackerError, ProfileError):
            await self._session.rollback()
            raise
        hydrated: HydratedPlanDto = self._tracker.hydrate_plan(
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
        return plan_mapper.to_response(hydrated)

    def _profile_from_progress(self, request: SaveTransferProgressRequest) -> CcTransferProfile:
        return CcTransferProfile(
            track="cc_transfer",
            collegeId=request.cc_id,
            gpa=min(request.current_gpa, 4.0),
            majorGpa=min(request.current_gpa, 4.0),
            completedUnits=min(request.completed_transferable_units, 120),
            completedCourseCodes=[],
            intendedMajor=request.major_slug,
            targetSchoolIds=request.target_school_ids,
        )
