from fastapi import APIRouter, Depends

from src.api.deps import data_platform_orchestrator
from src.modules.data_platform.mappers.platform import to_provenance_response, to_release_response
from src.modules.data_platform.orchestrator import DataPlatformOrchestrator
from src.modules.data_platform.responses.platform import DataReleaseResponse, InstitutionProvenanceResponse

router = APIRouter(prefix="/api/v1/data-platform")


@router.get("/releases/latest", response_model=DataReleaseResponse)
async def get_latest_data_release(
    orchestrator: DataPlatformOrchestrator = Depends(data_platform_orchestrator),
) -> DataReleaseResponse:
    return to_release_response(await orchestrator.get_latest_published_release())


@router.get("/institutions/{slug}/provenance", response_model=InstitutionProvenanceResponse)
async def get_institution_provenance(
    slug: str,
    orchestrator: DataPlatformOrchestrator = Depends(data_platform_orchestrator),
) -> InstitutionProvenanceResponse:
    return to_provenance_response(await orchestrator.get_institution_provenance(slug))
