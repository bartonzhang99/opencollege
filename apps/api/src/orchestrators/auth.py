from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.schemas.auth import (
    AuthResponse,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenRefreshResponse,
    UserResponse,
)
from src.services.auth import AuthError, AuthService


class AuthOrchestrator:
    def __init__(self, session: AsyncSession, auth: AuthService) -> None:
        self._session = session
        self._auth = auth

    async def register(self, request: RegisterRequest) -> AuthResponse:
        try:
            result = await self._auth.register(
                email=str(request.email),
                password=request.password,
                display_name=request.display_name,
                preferred_locale=request.preferred_locale,
                claim_profile_id=request.claim_profile_id,
            )
            await self._session.commit()
            return result
        except AuthError:
            await self._session.rollback()
            raise
        except IntegrityError as exc:
            await self._session.rollback()
            raise AuthError(409, "An account with this email already exists") from exc

    async def login(self, request: LoginRequest) -> AuthResponse:
        try:
            result = await self._auth.login(
                email=str(request.email),
                password=request.password,
                claim_profile_id=request.claim_profile_id,
            )
            await self._session.commit()
            return result
        except AuthError:
            await self._session.rollback()
            raise

    async def refresh(self, request: RefreshRequest) -> TokenRefreshResponse:
        try:
            result = await self._auth.refresh(request.refresh_token)
            await self._session.commit()
            return result
        except AuthError:
            await self._session.rollback()
            raise

    async def logout(self, request: LogoutRequest) -> None:
        await self._auth.logout(request.refresh_token)
        await self._session.commit()

    async def me(self, user_id: str) -> UserResponse:
        user = await self._auth.get_user(user_id)
        return await self._auth.to_user_response(user)
