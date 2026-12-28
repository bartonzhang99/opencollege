from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.api.deps import application_plan_orchestrator, get_optional_user
from src.modules.application_plan.errors import ApplicationPlanError
from src.modules.application_plan.orchestrator import ApplicationPlanOrchestrator
from src.modules.application_plan.requests.plan import (
    CreateApplicationPlanTaskRequest,
    SetupApplicationPlanRequest,
    UpdateApplicationPlanTaskRequest,
)
from src.modules.application_plan.responses.plan import ApplicationPlanResponse
from src.modules.auth.dtos.user import UserDto
from src.services.profile import ProfileError

router = APIRouter(prefix="/api/plan")


def _raise_plan(error: ApplicationPlanError | ProfileError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.get("", response_model=ApplicationPlanResponse)
async def get_application_plan(
    profile_id: str | None = Query(default=None, max_length=36),
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: ApplicationPlanOrchestrator = Depends(application_plan_orchestrator),
) -> ApplicationPlanResponse:
    try:
        return await orchestrator.load_application_plan(user=user, profile_id=profile_id)
    except (ApplicationPlanError, ProfileError) as error:
        _raise_plan(error)
        raise


@router.post("/setup", response_model=ApplicationPlanResponse, status_code=status.HTTP_201_CREATED)
async def setup_application_plan(
    request: SetupApplicationPlanRequest,
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: ApplicationPlanOrchestrator = Depends(application_plan_orchestrator),
) -> ApplicationPlanResponse:
    try:
        return await orchestrator.setup_application_plan_and_generate_tasks(user=user, request=request)
    except (ApplicationPlanError, ProfileError) as error:
        _raise_plan(error)
        raise


@router.patch("/tasks/{task_id}", response_model=ApplicationPlanResponse)
async def update_application_plan_task(
    task_id: str,
    request: UpdateApplicationPlanTaskRequest,
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: ApplicationPlanOrchestrator = Depends(application_plan_orchestrator),
) -> ApplicationPlanResponse:
    try:
        return await orchestrator.update_application_plan_task(
            user=user,
            profile_id=request.profile_id,
            task_id=task_id,
            request=request,
        )
    except (ApplicationPlanError, ProfileError) as error:
        _raise_plan(error)
        raise


@router.post("/tasks", response_model=ApplicationPlanResponse, status_code=status.HTTP_201_CREATED)
async def create_application_plan_task(
    request: CreateApplicationPlanTaskRequest,
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: ApplicationPlanOrchestrator = Depends(application_plan_orchestrator),
) -> ApplicationPlanResponse:
    try:
        return await orchestrator.add_custom_application_plan_task(user=user, request=request)
    except (ApplicationPlanError, ProfileError) as error:
        _raise_plan(error)
        raise


@router.delete("/tasks/{task_id}", response_model=ApplicationPlanResponse)
async def delete_application_plan_task(
    task_id: str,
    profile_id: str | None = Query(default=None, max_length=36),
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: ApplicationPlanOrchestrator = Depends(application_plan_orchestrator),
) -> ApplicationPlanResponse:
    try:
        return await orchestrator.delete_application_plan_task(
            user=user,
            profile_id=profile_id,
            task_id=task_id,
        )
    except (ApplicationPlanError, ProfileError) as error:
        _raise_plan(error)
        raise
