from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.dtos.user import UserDto
from src.schemas.api import CounselorRequest, CounselorResponse
from src.services.counselor import CounselorService
from src.services.knowledge_retrieval import KnowledgeRetrievalService
from src.services.quota import CounselorQuotaExceeded, CounselorQuotaService
from src.services.rate_limit import CounselorRateLimitService


class CounselorOrchestrator:
    def __init__(
        self,
        retrieval: KnowledgeRetrievalService,
        counselor: CounselorService,
        quota: CounselorQuotaService | None = None,
        session: AsyncSession | None = None,
        rate_limit: CounselorRateLimitService | None = None,
    ) -> None:
        self._retrieval = retrieval
        self._counselor = counselor
        self._quota = quota
        self._session = session
        self._rate_limit = rate_limit

    async def chat(
        self,
        request: CounselorRequest,
        *,
        user: UserDto | None = None,
        anonymous_key: str = "anonymous",
    ) -> CounselorResponse:
        if self._rate_limit is not None:
            rate_key = f"user:{user.id}" if user is not None else anonymous_key
            self._rate_limit.check_counselor_rate_limit(rate_key)
        if self._quota is not None:
            try:
                await self._quota.consume_counselor_quota(user=user, anonymous_key=anonymous_key)
                if self._session is not None:
                    await self._session.commit()
            except CounselorQuotaExceeded:
                if self._session is not None:
                    await self._session.rollback()
                raise
        schools, pathways, citations = await self._retrieval.retrieve(request.message)
        return await self._counselor.answer(
            message=request.message,
            locale=request.locale,
            schools=schools,
            pathways=pathways,
            citations=citations,
        )
