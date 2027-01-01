import hmac
import logging
import math
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from src.config import settings
from src.integrations.email.dtos import EmailMessageDto
from src.integrations.email.exceptions import EmailDeliveryError
from src.integrations.email.sender import EmailSender
from src.integrations.google_auth.dtos import GoogleIdentityDto
from src.integrations.google_auth.wrapper import GoogleAuthVerifier
from src.models.ids import new_uuid, utcnow
from src.modules.auth.codes import create_email_code, hash_email_code
from src.modules.auth.dtos.email_code import EmailCodeDto, EmailCodePurpose
from src.modules.auth.dtos.refresh_token import RefreshTokenDto
from src.modules.auth.dtos.session import TokenPairDto
from src.modules.auth.dtos.user import PreferredLocale, UserDto
from src.modules.auth.emails import build_code_email
from src.modules.auth.errors import AuthError, DuplicateEmailError, TooManyEmailCodesError
from src.modules.auth.passwords import hash_password, normalize_email, verify_password
from src.modules.auth.repository import EmailCodeRepository, RefreshTokenRepository, UserRepository
from src.modules.auth.tokens import (
    create_access_token,
    create_refresh_token_value,
    decode_access_token,
    hash_refresh_token,
    refresh_expiry,
)
from src.shared.rate_limit import SlidingWindow

logger = logging.getLogger(__name__)

EMAIL_CODE_LIFETIME = timedelta(minutes=15)
EMAIL_CODE_MAX_ATTEMPTS = 5
# (time window, codes allowed in it) for one account and purpose. The daily limit also caps
# guessing: 10 codes with 5 attempts each is a 1 in 2 million chance a day. A 6-digit code would
# give someone who tries many accounts at once a real chance.
EMAIL_CODE_LIMITS = ((timedelta(minutes=1), 1), (timedelta(hours=1), 5), (timedelta(days=1), 10))


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        refresh_tokens: RefreshTokenRepository,
        google_auth: GoogleAuthVerifier,
    ) -> None:
        self._users = users
        self._refresh_tokens = refresh_tokens
        self._google_auth = google_auth

    async def create_user_account(
        self,
        *,
        email: str,
        password: str,
        display_name: str | None,
        preferred_locale: PreferredLocale | None,
    ) -> UserDto:
        normalized = normalize_email(email)
        if await self._users.exists_by_email(normalized):
            raise DuplicateEmailError()
        now = utcnow()
        user = UserDto(
            id=new_uuid(),
            email=normalized,
            password_hash=hash_password(password),
            google_sub=None,
            display_name=display_name.strip() if display_name and display_name.strip() else None,
            preferred_locale=preferred_locale or "en",
            plan_tier="free",
            counselor_queries_used=0,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        return await self._users.insert(user)

    async def verify_user_credentials(self, *, email: str, password: str) -> UserDto:
        user = await self._users.find_by_email(normalize_email(email))
        password_ok = verify_password(password, user.password_hash if user is not None else None)
        if user is None or user.password_hash is None or not password_ok or not user.is_active:
            raise AuthError(401, "Invalid email or password")
        # A Google sign-in may have removed this password while it was being checked.
        locked = await self._users.lock_by_id(user.id)
        if locked is None or not locked.is_active or locked.password_hash != user.password_hash:
            raise AuthError(401, "Invalid email or password")
        return locked

    def verify_google_id_token(self, id_token: str) -> GoogleIdentityDto:
        return self._google_auth.verify_id_token(id_token)

    async def authenticate_google_identity(
        self,
        *,
        identity: GoogleIdentityDto,
        preferred_locale: PreferredLocale | None,
    ) -> UserDto:
        if not identity.email_verified:
            raise AuthError(401, "Invalid Google credential")
        user = await self._users.find_by_google_sub(identity.sub)
        if user is None:
            user = await self._link_or_create_google_user(identity, preferred_locale)
        elif user.password_hash is not None and user.email_verified_at is None:
            # Linked before linking removed an unproven password.
            user = await self._link_google_identity(user.id, identity)
        if not user.is_active:
            raise AuthError(401, "Invalid Google credential")
        return user

    async def _link_or_create_google_user(
        self,
        identity: GoogleIdentityDto,
        preferred_locale: PreferredLocale | None,
    ) -> UserDto:
        existing = await self._users.find_by_email(normalize_email(identity.email))
        if existing is not None:
            return await self._link_google_identity(existing.id, identity)
        now = utcnow()
        display_name = identity.display_name.strip() if identity.display_name else None
        user = UserDto(
            id=new_uuid(),
            email=normalize_email(identity.email),
            password_hash=None,
            google_sub=identity.sub,
            email_verified_at=now,
            display_name=display_name or None,
            preferred_locale=preferred_locale or "en",
            plan_tier="free",
            counselor_queries_used=0,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        return await self._users.insert(user)

    async def _link_google_identity(self, user_id: str, identity: GoogleIdentityDto) -> UserDto:
        """Hand the account to the person who proved that they own its email.

        Until the email is confirmed, someone else may have set the password. That password and
        every session from before then stop working. A confirmed account keeps both.
        """
        user = await self._users.lock_by_id(user_id)
        if user is None or (user.google_sub and user.google_sub != identity.sub):
            raise AuthError(401, "Invalid Google credential")
        if user.password_hash is not None and user.email_verified_at is None:
            await self._refresh_tokens.revoke_all_for_user(user.id)
            user = replace(user, password_hash=None, token_version=user.token_version + 1)
        # A person can change the email of their Google account, so check that it is still this one.
        if user.email_verified_at is None and normalize_email(identity.email) == user.email:
            user = replace(user, email_verified_at=utcnow())
        return await self._users.update(replace(user, google_sub=identity.sub))

    async def lock_active_user(self, user_id: str) -> UserDto:
        user = await self._users.lock_by_id(user_id)
        if user is None or not user.is_active:
            raise AuthError(401, "Invalid or expired token")
        return user

    async def lock_active_user_by_email(self, email: str) -> UserDto | None:
        found = await self._users.find_by_email(normalize_email(email))
        user = await self._users.lock_by_id(found.id) if found is not None else None
        return user if user is not None and user.is_active else None

    async def confirm_email(self, user: UserDto) -> UserDto:
        return await self._users.update(replace(user, email_verified_at=utcnow()))

    def hash_new_password(self, password: str) -> str:
        """Slow on purpose. Call it before any lookup, so that the time doesn't show whether an account exists."""
        return hash_password(password)

    async def replace_password(self, user: UserDto, password_hash: str) -> UserDto:
        """Save a password set with an emailed code, and end every earlier session."""
        await self._refresh_tokens.revoke_all_for_user(user.id)
        return await self._users.update(
            replace(
                user,
                password_hash=password_hash,
                email_verified_at=user.email_verified_at or utcnow(),
                token_version=user.token_version + 1,
            )
        )

    async def authenticate_access_token(self, access_token: str) -> UserDto:
        claims = decode_access_token(access_token)
        if claims is None:
            raise AuthError(401, "Invalid or expired token")
        user = await self.get_active_user(claims.user_id)
        if user.token_version != claims.token_version:
            raise AuthError(401, "Invalid or expired token")
        return user

    async def get_active_user(self, user_id: str) -> UserDto:
        user = await self._users.find_by_id(user_id)
        if user is None or not user.is_active:
            raise AuthError(401, "Invalid or expired token")
        return user

    async def issue_token_pair(self, user: UserDto) -> TokenPairDto:
        refresh_value = create_refresh_token_value()
        await self._refresh_tokens.insert(
            RefreshTokenDto(
                id=new_uuid(),
                user_id=user.id,
                token_hash=hash_refresh_token(refresh_value),
                expires_at=refresh_expiry(),
                revoked_at=None,
                created_at=utcnow(),
            )
        )
        return TokenPairDto(
            user=user,
            access_token=create_access_token(user.id, user.token_version),
            refresh_token=refresh_value,
        )

    async def rotate_refresh_token(self, refresh_token: str) -> TokenPairDto:
        stored = await self._require_active_refresh_token(refresh_token)
        user = await self._users.lock_by_id(stored.user_id)
        if user is None or not user.is_active or not await self._refresh_tokens.revoke_if_active(stored.id):
            raise AuthError(401, "Invalid refresh token")
        return await self.issue_token_pair(user)

    async def revoke_refresh_token(self, refresh_token: str) -> None:
        stored = await self._refresh_tokens.find_by_token_hash(hash_refresh_token(refresh_token))
        if stored is not None:
            await self._refresh_tokens.revoke_if_active(stored.id)

    async def _require_active_refresh_token(self, refresh_token: str) -> RefreshTokenDto:
        stored = await self._refresh_tokens.find_by_token_hash(hash_refresh_token(refresh_token))
        if stored is None or stored.revoked_at is not None:
            raise AuthError(401, "Invalid refresh token")
        if stored.expires_at <= datetime.now(UTC):
            raise AuthError(401, "Invalid refresh token")
        return stored


class EmailCodeService:
    """Creates, sends and checks the codes. Lock the account's row before `issue_code` or `use_code`."""

    def __init__(self, codes: EmailCodeRepository, sender: EmailSender, visitors: SlidingWindow) -> None:
        self._codes = codes
        self._sender = sender
        self._visitors = visitors

    def count_visitor_email(self, visitor: str) -> None:
        """Limit the emails that one visitor can trigger, across all accounts.

        The count stays if the request fails later, so it can be a little higher than the emails sent.
        """
        retry_after = self._visitors.hit(
            visitor,
            [(3600, settings.email_visitor_hourly_limit), (86400, settings.email_visitor_daily_limit)],
        )
        if retry_after is not None:
            raise TooManyEmailCodesError(retry_after)

    async def issue_code(self, user: UserDto, purpose: EmailCodePurpose) -> EmailMessageDto:
        """Save a new code, which replaces the last one, and return the email that carries it."""
        now = utcnow()
        await self._codes.delete_older_than(user.id, now - EMAIL_CODE_LIMITS[-1][0])
        sent = [code.created_at for code in await self._codes.list_newest_first(user.id, purpose)]
        waits = [
            sent[limit - 1] + window - now for window, limit in EMAIL_CODE_LIMITS if len(sent) >= limit
        ]
        wait = max(waits, default=timedelta())
        if wait > timedelta():
            raise TooManyEmailCodesError(math.ceil(wait.total_seconds()))
        code = create_email_code()
        await self._codes.insert(
            EmailCodeDto(
                id=new_uuid(),
                user_id=user.id,
                purpose=purpose,
                code_hash=hash_email_code(code, user_id=user.id, purpose=purpose),
                expires_at=now + EMAIL_CODE_LIFETIME,
                attempts=0,
                used_at=None,
                created_at=now,
            )
        )
        return build_code_email(
            to=user.email,
            code=code,
            purpose=purpose,
            locale=user.preferred_locale,
            minutes=int(EMAIL_CODE_LIFETIME.total_seconds() // 60),
        )

    async def use_code(self, user: UserDto, purpose: EmailCodePurpose, code: str) -> bool:
        """Count the attempt, and return whether the code was right. Commit in both cases."""
        now = utcnow()
        newest = next(iter(await self._codes.list_newest_first(user.id, purpose)), None)
        if newest is None or newest.used_at is not None or newest.expires_at <= now:
            return False
        if newest.attempts >= EMAIL_CODE_MAX_ATTEMPTS:
            return False
        expected = hash_email_code(code, user_id=user.id, purpose=purpose)
        is_right = hmac.compare_digest(newest.code_hash, expected)
        await self._codes.update(
            replace(newest, attempts=newest.attempts + 1, used_at=now if is_right else None)
        )
        return is_right

    async def send_email(self, message: EmailMessageDto) -> bool:
        """Send after the commit, so that a slow provider never holds the account's row."""
        try:
            await self._sender.send(message)
        except EmailDeliveryError as error:
            logger.error("Could not send an email: %s", error)
            return False
        return True
