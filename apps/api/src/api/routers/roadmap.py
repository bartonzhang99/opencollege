from fastapi import APIRouter, Depends

from src.api.deps import roadmap_orchestrator
from src.orchestrators.roadmap import RoadmapOrchestrator
from src.schemas.api import Roadmap, StudentProfile

router = APIRouter()


@router.post("/api/roadmap", response_model=Roadmap, response_model_by_alias=True)
async def build_roadmap(
    profile: StudentProfile,
    orchestrator: RoadmapOrchestrator = Depends(roadmap_orchestrator),
) -> Roadmap:
    return await orchestrator.build(profile)
