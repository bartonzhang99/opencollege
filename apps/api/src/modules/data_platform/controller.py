from fastapi import APIRouter, Depends, HTTPException

from src.api.deps import data_platform_orchestrator
from src.modules.data_platform.errors import DataPlatformError
from src.modules.data_platform.mappers.platform import to_provenance_response, to_release_response
from src.modules.data_platform.orchestrator import DataPlatformOrchestrator
from src.modules.data_platform.responses.platform import DataReleaseResponse, InstitutionProvenanceResponse

router = APIRouter(prefix="/api/v1/data-platform")


def _raise_platform(error: DataPlatformError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.get("/releases/latest", response_model=DataReleaseResponse)
async def get_latest_data_release(
    orchestrator: DataPlatformOrchestrator = Depends(data_platform_orchestrator),
) -> DataReleaseResponse:
    try:
        return to_release_response(await orchestrator.get_latest_published_release())
    except DataPlatformError as error:
        _raise_platform(error)
        raise


@router.get("/institutions/{slug}/provenance", response_model=InstitutionProvenanceResponse)
async def get_institution_provenance(
    slug: str,
    orchestrator: DataPlatformOrchestrator = Depends(data_platform_orchestrator),
) -> InstitutionProvenanceResponse:
    try:
        return to_provenance_response(await orchestrator.get_institution_provenance(slug))
    except DataPlatformError as error:
        _raise_platform(error)
        raise
