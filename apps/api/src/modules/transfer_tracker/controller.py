from fastapi import APIRouter, Depends, Query

from src.api.deps import get_optional_user, transfer_tracker_orchestrator
from src.modules.auth.dtos.user import UserDto
from src.modules.transfer_tracker.orchestrator import TransferTrackerOrchestrator
from src.modules.transfer_tracker.requests.progress import SaveTransferProgressRequest
from src.modules.transfer_tracker.responses.plan import HydratedPlanResponse, TransferTrackerOptionsResponse

router = APIRouter(prefix="/api/transfer-tracker")


@router.get("/options", response_model=TransferTrackerOptionsResponse)
async def get_transfer_tracker_options(
    orchestrator: TransferTrackerOrchestrator = Depends(transfer_tracker_orchestrator),
) -> TransferTrackerOptionsResponse:
    return orchestrator.list_transfer_tracker_options()


@router.get("/plan", response_model=HydratedPlanResponse)
async def get_transfer_tracker_plan(
    profile_id: str | None = Query(default=None, max_length=36),
    cc_id: str | None = Query(default=None),
    major: str | None = Query(default=None),
    target_schools: str | None = Query(default=None),
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: TransferTrackerOrchestrator = Depends(transfer_tracker_orchestrator),
) -> HydratedPlanResponse:
    schools = [item.strip() for item in target_schools.split(",") if item.strip()] if target_schools else None
    return await orchestrator.load_transfer_progress_plan(
        user=user,
        profile_id=profile_id,
        cc_id=cc_id,
        major_slug=major,
        target_school_ids=schools,
    )


@router.put("/progress", response_model=HydratedPlanResponse)
async def save_transfer_tracker_progress(
    request: SaveTransferProgressRequest,
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: TransferTrackerOrchestrator = Depends(transfer_tracker_orchestrator),
) -> HydratedPlanResponse:
    return await orchestrator.save_transfer_progress_and_evaluate(user=user, request=request)
