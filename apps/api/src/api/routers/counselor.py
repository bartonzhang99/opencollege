from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from src.api.deps import anonymous_counselor_key, counselor_orchestrator, get_optional_user
from src.modules.auth.dtos.user import UserDto
from src.orchestrators.counselor import CounselorOrchestrator
from src.schemas.api import CounselorRequest, CounselorResponse

router = APIRouter()


@router.post("/api/counselor/chat", response_model=CounselorResponse, response_model_by_alias=True)
async def counselor_chat(
    payload: CounselorRequest,
    request: Request,
    orchestrator: CounselorOrchestrator = Depends(counselor_orchestrator),
    user: UserDto | None = Depends(get_optional_user),
) -> CounselorResponse:
    return await orchestrator.chat(
        payload,
        user=user,
        anonymous_key=anonymous_counselor_key(request),
    )


@router.post("/api/counselor/stream")
async def counselor_stream(
    payload: CounselorRequest,
    request: Request,
    orchestrator: CounselorOrchestrator = Depends(counselor_orchestrator),
    user: UserDto | None = Depends(get_optional_user),
) -> StreamingResponse:
    result = await orchestrator.chat(
        payload,
        user=user,
        anonymous_key=anonymous_counselor_key(request),
    )

    async def events():
        yield f"data: {result.model_dump_json(by_alias=True)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
