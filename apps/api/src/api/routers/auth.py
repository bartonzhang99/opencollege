from fastapi import APIRouter, Depends, HTTPException, Response, status

from src.api.deps import auth_orchestrator, get_current_user
from src.models.orm import User
from src.orchestrators.auth import AuthOrchestrator
from src.schemas.auth import (
    AuthResponse,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenRefreshResponse,
    UserResponse,
)
from src.services.auth import AuthError

router = APIRouter(prefix="/api/auth")


def _raise_auth(error: AuthError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    orchestrator: AuthOrchestrator = Depends(auth_orchestrator),
) -> AuthResponse:
    try:
        return await orchestrator.register(request)
    except AuthError as error:
        _raise_auth(error)
        raise


@router.post("/login", response_model=AuthResponse)
async def login(
    request: LoginRequest,
    orchestrator: AuthOrchestrator = Depends(auth_orchestrator),
) -> AuthResponse:
    try:
        return await orchestrator.login(request)
    except AuthError as error:
        _raise_auth(error)
        raise


@router.post("/refresh", response_model=TokenRefreshResponse)
async def refresh(
    request: RefreshRequest,
    orchestrator: AuthOrchestrator = Depends(auth_orchestrator),
) -> TokenRefreshResponse:
    try:
        return await orchestrator.refresh(request)
    except AuthError as error:
        _raise_auth(error)
        raise


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: LogoutRequest,
    orchestrator: AuthOrchestrator = Depends(auth_orchestrator),
) -> Response:
    await orchestrator.logout(request)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserResponse)
async def me(
    user: User = Depends(get_current_user),
    orchestrator: AuthOrchestrator = Depends(auth_orchestrator),
) -> UserResponse:
    try:
        return await orchestrator.me(user.id)
    except AuthError as error:
        _raise_auth(error)
        raise
