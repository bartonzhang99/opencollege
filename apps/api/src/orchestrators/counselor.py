from src.schemas.api import CounselorRequest, CounselorResponse
from src.services.counselor import CounselorService
from src.services.knowledge_retrieval import KnowledgeRetrievalService


class CounselorOrchestrator:
    def __init__(
        self,
        retrieval: KnowledgeRetrievalService,
        counselor: CounselorService,
    ) -> None:
        self._retrieval = retrieval
        self._counselor = counselor

    async def chat(self, request: CounselorRequest) -> CounselorResponse:
        schools, pathways, citations = await self._retrieval.retrieve(request.message)
        return await self._counselor.answer(
            message=request.message,
            locale=request.locale,
            schools=schools,
            pathways=pathways,
            citations=citations,
        )
