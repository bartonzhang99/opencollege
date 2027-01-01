from sqlalchemy.ext.asyncio import AsyncSession

from src.integrations.email.dtos import EmailMessageDto
from src.modules.auth.dtos.user import UserDto
from src.modules.auth.errors import EmailNotSentError, InvalidEmailCodeError, TooManyEmailCodesError
from src.modules.auth.mappers import session as session_mapper
from src.modules.auth.mappers import user as user_mapper
from src.modules.auth.requests.forgot_password import ForgotPasswordRequest
from src.modules.auth.requests.google_login import GoogleLoginRequest
from src.modules.auth.requests.login import LoginRequest
from src.modules.auth.requests.logout import LogoutRequest
from src.modules.auth.requests.refresh import RefreshRequest
from src.modules.auth.requests.register import RegisterRequest
from src.modules.auth.requests.reset_password import ResetPasswordRequest
from src.modules.auth.requests.verify_email import VerifyEmailRequest
from src.modules.auth.responses.auth import AuthResponse
from src.modules.auth.responses.token_refresh import TokenRefreshResponse
from src.modules.auth.responses.user import UserResponse
from src.modules.auth.service import AuthService, EmailCodeService
from src.services.profile import ProfileService
from src.shared.unit_of_work import unit_of_work


class AuthOrchestrator:
    def __init__(
        self,
        session: AsyncSession,
        auth: AuthService,
        profiles: ProfileService,
        codes: EmailCodeService,
    ) -> None:
        self._session = session
        self._auth = auth
        self._profiles = profiles
        self._codes = codes

    async def register_user_and_claim_profile(
        self, request: RegisterRequest, visitor: str
    ) -> tuple[AuthResponse, EmailMessageDto | None]:
        """Return the session, and the email to send after the answer.

        Past the visitor's limit, the account is still created, but without an email. A whole class
        can share one address, and each student can ask for a code later.
        """
        async with unit_of_work(self._session):
            user = await self._auth.create_user_account(
                email=str(request.email),
                password=request.password,
                display_name=request.display_name,
                preferred_locale=request.preferred_locale,
            )
            email: EmailMessageDto | None = None
            try:
                self._codes.count_visitor_email(visitor)
                email = await self._codes.issue_code(user, "verify_email")
            except TooManyEmailCodesError:
                pass
            return await self._start_session(user, request.claim_profile_id), email

    async def authenticate_user_session(self, request: LoginRequest) -> AuthResponse:
        async with unit_of_work(self._session):
            user = await self._auth.verify_user_credentials(
                email=str(request.email),
                password=request.password,
            )
            return await self._start_session(user, request.claim_profile_id)

    async def authenticate_google_user_session(self, request: GoogleLoginRequest) -> AuthResponse:
        async with unit_of_work(self._session):
            identity = self._auth.verify_google_id_token(request.id_token)
            user = await self._auth.authenticate_google_identity(
                identity=identity,
                preferred_locale=request.preferred_locale,
            )
            return await self._start_session(user, request.claim_profile_id)

    async def rotate_user_session(self, request: RefreshRequest) -> TokenRefreshResponse:
        async with unit_of_work(self._session):
            tokens = await self._auth.rotate_refresh_token(request.refresh_token)
            return session_mapper.to_refresh_response(tokens)

    async def logout_user_session(self, request: LogoutRequest) -> None:
        async with unit_of_work(self._session):
            await self._auth.revoke_refresh_token(request.refresh_token)

    async def get_current_user_account(self, user_id: str) -> UserResponse:
        user = await self._auth.get_active_user(user_id)
        return user_mapper.to_response(
            user,
            profile_id=await self._profiles.find_latest_profile_id(user.id),
        )

    async def send_verification_code(self, user_id: str, visitor: str) -> None:
        async with unit_of_work(self._session):
            user = await self._auth.lock_active_user(user_id)
            if user.email_verified_at is not None:
                return
            email = await self._codes.issue_code(user, "verify_email")
            self._codes.count_visitor_email(visitor)
        if not await self._codes.send_email(email):
            raise EmailNotSentError()

    async def verify_email(self, user_id: str, request: VerifyEmailRequest) -> UserResponse:
        async with unit_of_work(self._session):
            user = await self._auth.lock_active_user(user_id)
            is_verified = user.email_verified_at is not None
            if not is_verified and await self._codes.use_code(user, "verify_email", request.code):
                await self._auth.confirm_email(user)
                is_verified = True
        # Raise after the commit, which counts the failed attempt.
        if not is_verified:
            raise InvalidEmailCodeError()
        return await self.get_current_user_account(user_id)

    async def request_password_reset(
        self, request: ForgotPasswordRequest, visitor: str
    ) -> EmailMessageDto | None:
        """Return the email to send. The caller must answer the same with or without one."""
        # Count before the lookup, so that the limit doesn't show which emails have an account.
        self._codes.count_visitor_email(visitor)
        async with unit_of_work(self._session):
            user = await self._auth.lock_active_user_by_email(str(request.email))
            if user is None:
                return None
            try:
                return await self._codes.issue_code(user, "reset_password")
            except TooManyEmailCodesError:
                return None

    async def reset_password(self, request: ResetPasswordRequest) -> AuthResponse:
        password_hash = self._auth.hash_new_password(request.new_password)
        response: AuthResponse | None = None
        async with unit_of_work(self._session):
            user = await self._auth.lock_active_user_by_email(str(request.email))
            if user is not None and await self._codes.use_code(user, "reset_password", request.code):
                user = await self._auth.replace_password(user, password_hash)
                response = await self._start_session(user, request.claim_profile_id)
        # Raise after the commit, which counts the failed attempt.
        if response is None:
            raise InvalidEmailCodeError()
        return response

    async def send_email(self, email: EmailMessageDto) -> None:
        """Send without reporting a failure. The person can ask for another code."""
        await self._codes.send_email(email)

    async def _start_session(self, user: UserDto, claim_profile_id: str | None) -> AuthResponse:
        await self._claim_profile(user, claim_profile_id)
        tokens = await self._auth.issue_token_pair(user)
        return session_mapper.to_response(
            tokens,
            profile_id=await self._profiles.find_latest_profile_id(user.id),
        )

    async def _claim_profile(self, user: UserDto, claim_profile_id: str | None) -> None:
        if not claim_profile_id:
            return
        await self._profiles.claim_anonymous_profile(claim_profile_id, user.id)
