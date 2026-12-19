from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.deps import institution_service
from src.schemas.api import ExplorerResponse, InstitutionDetail, MajorsResponse
from src.services.institution import InstitutionService

router = APIRouter()


@router.get("/api/majors", response_model=MajorsResponse, response_model_by_alias=True)
async def majors(service: InstitutionService = Depends(institution_service)) -> MajorsResponse:
    return MajorsResponse(majors=await service.list_majors())


@router.get("/api/institutions/{slug}", response_model=InstitutionDetail, response_model_by_alias=True)
async def institution_detail(
    slug: str,
    service: InstitutionService = Depends(institution_service),
) -> InstitutionDetail:
    detail = await service.get_detail(slug)
    if detail is None:
        raise HTTPException(status_code=404, detail="Institution not found")
    return detail


@router.get("/api/explorer", response_model=ExplorerResponse, response_model_by_alias=True)
async def explorer(
    track: str | None = Query(default=None),
    q: str | None = Query(default=None),
    major: str | None = Query(default=None),
    tagOnly: bool = Query(default=False),
    collegeId: str | None = Query(default=None),
    universityId: str | None = Query(default=None),
    service: InstitutionService = Depends(institution_service),
) -> ExplorerResponse:
    institutions, pathways = await service.explore(
        track=track,
        query=q,
        major=major,
        tag_only=tagOnly,
        college_id=collegeId,
        university_id=universityId,
    )
    return ExplorerResponse(institutions=institutions, pathways=pathways)
