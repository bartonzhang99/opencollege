from sqlalchemy.ext.asyncio import AsyncSession

from src.integrations.google_auth.exceptions import (
    GoogleAuthNotConfiguredError,
    GoogleTokenVerificationError,
)
from src.modules.auth.dtos.user import UserDto
from src.modules.auth.errors import AuthError, DuplicateEmailError
from src.modules.auth.mappers import session as session_mapper
from src.modules.auth.mappers import user as user_mapper
from src.modules.auth.requests.google_login import GoogleLoginRequest
from src.modules.auth.requests.login import LoginRequest
from src.modules.auth.requests.logout import LogoutRequest
from src.modules.auth.requests.refresh import RefreshRequest
from src.modules.auth.requests.register import RegisterRequest
from src.modules.auth.responses.auth import AuthResponse
from src.modules.auth.responses.token_refresh import TokenRefreshResponse
from src.modules.auth.responses.user import UserResponse
from src.modules.auth.service import AuthService
from src.services.profile import ProfileService


class AuthOrchestrator:
    def __init__(
        self,
        session: AsyncSession,
        auth: AuthService,
        profiles: ProfileService,
    ) -> None:
        self._session = session
        self._auth = auth
        self._profiles = profiles

    async def register_user_and_claim_profile(self, request: RegisterRequest) -> AuthResponse:
        try:
            user = await self._auth.create_user_account(
                email=str(request.email),
                password=request.password,
                display_name=request.display_name,
                preferred_locale=request.preferred_locale,
            )
            await self._claim_profile(user, request.claim_profile_id)
            tokens = await self._auth.issue_token_pair(user)
            await self._session.commit()
            return session_mapper.to_response(
                tokens,
                profile_id=await self._profiles.find_latest_profile_id(user.id),
            )
        except (AuthError, DuplicateEmailError):
            await self._session.rollback()
            raise

    async def authenticate_user_session(self, request: LoginRequest) -> AuthResponse:
        try:
            user = await self._auth.verify_user_credentials(
                email=str(request.email),
                password=request.password,
            )
            await self._claim_profile(user, request.claim_profile_id)
            tokens = await self._auth.issue_token_pair(user)
            await self._session.commit()
            return session_mapper.to_response(
                tokens,
                profile_id=await self._profiles.find_latest_profile_id(user.id),
            )
        except AuthError:
            await self._session.rollback()
            raise

    async def authenticate_google_user_session(self, request: GoogleLoginRequest) -> AuthResponse:
        try:
            identity = self._auth.verify_google_id_token(request.id_token)
            user = await self._auth.authenticate_google_identity(
                identity=identity,
                preferred_locale=request.preferred_locale,
            )
            await self._claim_profile(user, request.claim_profile_id)
            tokens = await self._auth.issue_token_pair(user)
            await self._session.commit()
            return session_mapper.to_response(
                tokens,
                profile_id=await self._profiles.find_latest_profile_id(user.id),
            )
        except (
            AuthError,
            DuplicateEmailError,
            GoogleAuthNotConfiguredError,
            GoogleTokenVerificationError,
        ):
            await self._session.rollback()
            raise

    async def rotate_user_session(self, request: RefreshRequest) -> TokenRefreshResponse:
        try:
            tokens = await self._auth.rotate_refresh_token(request.refresh_token)
            await self._session.commit()
            return session_mapper.to_refresh_response(tokens)
        except AuthError:
            await self._session.rollback()
            raise

    async def logout_user_session(self, request: LogoutRequest) -> None:
        await self._auth.revoke_refresh_token(request.refresh_token)
        await self._session.commit()

    async def get_current_user_account(self, user_id: str) -> UserResponse:
        user = await self._auth.get_active_user(user_id)
        return user_mapper.to_response(
            user,
            profile_id=await self._profiles.find_latest_profile_id(user.id),
        )

    async def _claim_profile(self, user: UserDto, claim_profile_id: str | None) -> None:
        if not claim_profile_id:
            return
        await self._profiles.claim_anonymous_profile(claim_profile_id, user.id)
