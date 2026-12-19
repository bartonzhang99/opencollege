from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from src.api.deps import counselor_orchestrator
from src.orchestrators.counselor import CounselorOrchestrator
from src.schemas.api import CounselorRequest, CounselorResponse

router = APIRouter()


@router.post("/api/counselor/chat", response_model=CounselorResponse, response_model_by_alias=True)
async def counselor_chat(
    request: CounselorRequest,
    orchestrator: CounselorOrchestrator = Depends(counselor_orchestrator),
) -> CounselorResponse:
    return await orchestrator.chat(request)


@router.post("/api/counselor/stream")
async def counselor_stream(
    request: CounselorRequest,
    orchestrator: CounselorOrchestrator = Depends(counselor_orchestrator),
) -> StreamingResponse:
    result = await orchestrator.chat(request)

    async def events():
        yield f"data: {result.model_dump_json(by_alias=True)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
