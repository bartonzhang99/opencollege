from src.models.orm import User
from src.repositories.anonymous_usage import AnonymousCounselorUsageRepository
from src.repositories.user import UserRepository
from src.schemas.auth import (
    ANONYMOUS_COUNSELOR_QUOTA,
    FREE_COUNSELOR_QUOTA,
    CounselorQuotaError,
)
from src.services.auth import as_plan_tier, quota_limit_for


class CounselorQuotaExceeded(Exception):
    def __init__(self, error: CounselorQuotaError) -> None:
        super().__init__(error.message)
        self.error = error


class CounselorQuotaService:
    def __init__(
        self,
        users: UserRepository,
        anonymous_usage: AnonymousCounselorUsageRepository,
    ) -> None:
        self._users = users
        self._anonymous_usage = anonymous_usage

    async def enforce_and_consume(self, *, user: User | None, anonymous_key: str) -> None:
        if user is not None:
            await self._consume_user(user)
            return
        await self._consume_anonymous(anonymous_key)

    async def _consume_user(self, user: User) -> None:
        limit = quota_limit_for(user.plan_tier)
        if limit is None:
            return
        if user.counselor_queries_used >= limit:
            raise CounselorQuotaExceeded(
                CounselorQuotaError(
                    message="Free counselor quota reached. Upgrade to keep asking.",
                    plan_tier=as_plan_tier(user.plan_tier),
                    counselor_queries_used=user.counselor_queries_used,
                    counselor_quota_limit=limit,
                )
            )
        await self._users.increment_counselor_queries(user)

    async def _consume_anonymous(self, anonymous_key: str) -> None:
        row = await self._anonymous_usage.get(anonymous_key)
        used = row.queries_used if row is not None else 0
        if used >= ANONYMOUS_COUNSELOR_QUOTA:
            raise CounselorQuotaExceeded(
                CounselorQuotaError(
                    message="Create a free account to keep using the counselor.",
                    plan_tier="anonymous",
                    counselor_queries_used=used,
                    counselor_quota_limit=ANONYMOUS_COUNSELOR_QUOTA,
                )
            )
        await self._anonymous_usage.increment(anonymous_key)


# Re-export for callers that only need the free-tier constant.
__all__ = [
    "ANONYMOUS_COUNSELOR_QUOTA",
    "CounselorQuotaExceeded",
    "CounselorQuotaService",
    "FREE_COUNSELOR_QUOTA",
]
