from fastapi import APIRouter, Depends

from src.api.deps import kb_repo
from src.repositories.kb import KnowledgeRepository
from src.schemas.api import KbStatusResponse

router = APIRouter()


@router.get("/api/kb/status", response_model=KbStatusResponse)
async def kb_status(repo: KnowledgeRepository = Depends(kb_repo)) -> KbStatusResponse:
    return KbStatusResponse(sources=await repo.list_sources(), lastRunAt=await repo.last_run_at())
