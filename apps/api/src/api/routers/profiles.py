from fastapi import APIRouter, Depends, Header, HTTPException, status

from src.api.deps import get_current_user, get_optional_user, profile_orchestrator
from src.modules.auth.dtos.user import UserDto
from src.orchestrators.profile import ProfileOrchestrator
from src.schemas.api import StudentProfile
from src.schemas.auth import SavedProfileResponse
from src.services.profile import ProfileError

router = APIRouter()


def _raise_profile(error: ProfileError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.post("/api/profiles", response_model=SavedProfileResponse, status_code=status.HTTP_201_CREATED)
async def save_profile(
    profile: StudentProfile,
    orchestrator: ProfileOrchestrator = Depends(profile_orchestrator),
    user: UserDto | None = Depends(get_optional_user),
    x_profile_id: str | None = Header(default=None, alias="X-Profile-Id"),
) -> SavedProfileResponse:
    try:
        return await orchestrator.save(profile, user=user, profile_id=x_profile_id)
    except ProfileError as error:
        _raise_profile(error)
        raise


@router.get("/api/profiles/me", response_model=SavedProfileResponse)
async def my_profile(
    orchestrator: ProfileOrchestrator = Depends(profile_orchestrator),
    user: UserDto = Depends(get_current_user),
) -> SavedProfileResponse:
    saved = await orchestrator.get_for_user(user)
    if saved is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return saved


@router.get("/api/profiles/{profile_id}", response_model=SavedProfileResponse)
async def get_profile(
    profile_id: str,
    orchestrator: ProfileOrchestrator = Depends(profile_orchestrator),
    user: UserDto | None = Depends(get_optional_user),
) -> SavedProfileResponse:
    try:
        return await orchestrator.get(profile_id, user=user)
    except ProfileError as error:
        _raise_profile(error)
        raise
