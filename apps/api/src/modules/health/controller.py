from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from src.api.deps import health_orchestrator
from src.modules.health.orchestrator import HealthOrchestrator
from src.modules.health.responses.health import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def get_health(
    orchestrator: HealthOrchestrator = Depends(health_orchestrator),
) -> HealthResponse | JSONResponse:
    payload = await orchestrator.check_api_health()
    if payload.status != "ok":
        return JSONResponse(status_code=503, content=payload.model_dump())
    return payload
