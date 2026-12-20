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
        resolved_profile_id = await self._resolve_profile_id(user=user, profile_id=profile_id, create=False)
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
            profile_id = await self._resolve_profile_id(
                user=user,
                profile_id=request.profile_id,
                create=True,
                request=request,
            )
            if profile_id is None:
                raise TransferTrackerError(400, "A profile_id is required to save transfer progress")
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

    async def _resolve_profile_id(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        create: bool,
        request: SaveTransferProgressRequest | None = None,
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
                    raise TransferTrackerError(403, error.detail) from error
                if error.status_code == 401:
                    raise TransferTrackerError(401, error.detail) from error
                if not create:
                    return profile_id
        if not create:
            return profile_id
        defaults = self._tracker.default_plan_fields()
        college_id = request.cc_id if request is not None else str(defaults["cc_id"])
        major_slug = request.major_slug if request is not None else str(defaults["major_slug"])
        targets = request.target_school_ids if request is not None else list(defaults["target_school_ids"])  # type: ignore[arg-type]
        gpa = request.current_gpa if request is not None else 0.0
        units = request.completed_transferable_units if request is not None else 0.0
        profile = CcTransferProfile(
            track="cc_transfer",
            collegeId=college_id,
            gpa=min(gpa, 4.0),
            majorGpa=min(gpa, 4.0),
            completedUnits=min(units, 120),
            completedCourseCodes=[],
            intendedMajor=major_slug,
            targetSchoolIds=targets,
        )
        try:
            saved_profile = await self._profiles.ensure_profile(
                profile,
                user=user,
                profile_id=profile_id,
            )
        except ProfileError as error:
            raise TransferTrackerError(error.status_code, error.detail) from error
        return saved_profile.id
