from src.modules.auth.dtos.user import UserDto
from src.modules.auth.mappers.user import as_plan_tier, quota_limit_for
from src.modules.auth.repository import UserRepository
from src.repositories.anonymous_usage import AnonymousCounselorUsageRepository
from src.schemas.auth import (
    ANONYMOUS_COUNSELOR_QUOTA,
    CounselorQuotaError,
)
from src.shared.errors import DomainError


class CounselorQuotaExceeded(DomainError):
    def __init__(self, error: CounselorQuotaError) -> None:
        super().__init__(402, error.model_dump())


class CounselorQuotaService:
    def __init__(
        self,
        users: UserRepository,
        anonymous_usage: AnonymousCounselorUsageRepository,
    ) -> None:
        self._users = users
        self._anonymous_usage = anonymous_usage

    async def consume_counselor_quota(self, *, user: UserDto | None, anonymous_key: str) -> None:
        if user is not None:
            await self._consume_user(user)
            return
        await self._consume_anonymous(anonymous_key)

    async def _consume_user(self, user: UserDto) -> None:
        limit = quota_limit_for(user.plan_tier)
        if limit is None:
            return
        if not await self._users.increment_counselor_queries_below_limit(user.id, limit):
            raise CounselorQuotaExceeded(
                CounselorQuotaError(
                    message="Free counselor quota reached. Upgrade to keep asking.",
                    plan_tier=as_plan_tier(user.plan_tier),
                    counselor_queries_used=max(user.counselor_queries_used, limit),
                    counselor_quota_limit=limit,
                )
            )

    async def _consume_anonymous(self, anonymous_key: str) -> None:
        if not await self._anonymous_usage.increment_below_limit(anonymous_key, ANONYMOUS_COUNSELOR_QUOTA):
            raise CounselorQuotaExceeded(
                CounselorQuotaError(
                    message="Create a free account to keep using the counselor.",
                    plan_tier="anonymous",
                    counselor_queries_used=ANONYMOUS_COUNSELOR_QUOTA,
                    counselor_quota_limit=ANONYMOUS_COUNSELOR_QUOTA,
                )
            )
