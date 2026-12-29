from fastapi import APIRouter, Depends, HTTPException, Response, status

from src.api.deps import auth_orchestrator, get_current_user
from src.integrations.google_auth.exceptions import (
    GoogleAuthNotConfiguredError,
    GoogleTokenVerificationError,
)
from src.modules.auth.dtos.user import UserDto
from src.modules.auth.orchestrator import AuthOrchestrator
from src.modules.auth.requests.google_login import GoogleLoginRequest
from src.modules.auth.requests.login import LoginRequest
from src.modules.auth.requests.logout import LogoutRequest
from src.modules.auth.requests.refresh import RefreshRequest
from src.modules.auth.requests.register import RegisterRequest
from src.modules.auth.responses.auth import AuthResponse
from src.modules.auth.responses.token_refresh import TokenRefreshResponse
from src.modules.auth.responses.user import UserResponse

router = APIRouter(prefix="/api/auth")


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    request: RegisterRequest,
    orchestrator: AuthOrchestrator = Depends(auth_orchestrator),
) -> AuthResponse:
    return await orchestrator.register_user_and_claim_profile(request)


@router.post("/login", response_model=AuthResponse)
async def login_user(
    request: LoginRequest,
    orchestrator: AuthOrchestrator = Depends(auth_orchestrator),
) -> AuthResponse:
    return await orchestrator.authenticate_user_session(request)


@router.post("/google", response_model=AuthResponse)
async def login_with_google(
    request: GoogleLoginRequest,
    orchestrator: AuthOrchestrator = Depends(auth_orchestrator),
) -> AuthResponse:
    try:
        return await orchestrator.authenticate_google_user_session(request)
    except GoogleAuthNotConfiguredError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured",
        ) from error
    except GoogleTokenVerificationError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google credential",
        ) from error


@router.post("/refresh", response_model=TokenRefreshResponse)
async def refresh_session(
    request: RefreshRequest,
    orchestrator: AuthOrchestrator = Depends(auth_orchestrator),
) -> TokenRefreshResponse:
    return await orchestrator.rotate_user_session(request)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout_user(
    request: LogoutRequest,
    orchestrator: AuthOrchestrator = Depends(auth_orchestrator),
) -> Response:
    await orchestrator.logout_user_session(request)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserResponse)
async def get_current_user_account(
    user: UserDto = Depends(get_current_user),
    orchestrator: AuthOrchestrator = Depends(auth_orchestrator),
) -> UserResponse:
    return await orchestrator.get_current_user_account(user.id)
