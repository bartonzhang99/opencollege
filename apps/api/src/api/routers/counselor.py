from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from src.api.deps import anonymous_counselor_key, counselor_orchestrator, get_optional_user
from src.modules.auth.dtos.user import UserDto
from src.orchestrators.counselor import CounselorOrchestrator
from src.schemas.api import CounselorRequest, CounselorResponse
from src.services.quota import CounselorQuotaExceeded
from src.services.rate_limit import CounselorRateLimitExceeded

router = APIRouter()


def _raise_quota(error: CounselorQuotaExceeded) -> None:
    raise HTTPException(status_code=402, detail=error.error.model_dump()) from error


def _raise_rate_limit(error: CounselorRateLimitExceeded) -> None:
    raise HTTPException(
        status_code=429,
        detail="Too many counselor requests. Retry later.",
        headers={"Retry-After": str(error.retry_after_seconds)},
    ) from error


@router.post("/api/counselor/chat", response_model=CounselorResponse, response_model_by_alias=True)
async def counselor_chat(
    payload: CounselorRequest,
    request: Request,
    orchestrator: CounselorOrchestrator = Depends(counselor_orchestrator),
    user: UserDto | None = Depends(get_optional_user),
) -> CounselorResponse:
    try:
        return await orchestrator.chat(
            payload,
            user=user,
            anonymous_key=anonymous_counselor_key(request),
        )
    except CounselorRateLimitExceeded as error:
        _raise_rate_limit(error)
        raise
    except CounselorQuotaExceeded as error:
        _raise_quota(error)
        raise


@router.post("/api/counselor/stream")
async def counselor_stream(
    payload: CounselorRequest,
    request: Request,
    orchestrator: CounselorOrchestrator = Depends(counselor_orchestrator),
    user: UserDto | None = Depends(get_optional_user),
) -> StreamingResponse:
    try:
        result = await orchestrator.chat(
            payload,
            user=user,
            anonymous_key=anonymous_counselor_key(request),
        )
    except CounselorRateLimitExceeded as error:
        _raise_rate_limit(error)
        raise
    except CounselorQuotaExceeded as error:
        _raise_quota(error)
        raise

    async def events():
        yield f"data: {result.model_dump_json(by_alias=True)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
