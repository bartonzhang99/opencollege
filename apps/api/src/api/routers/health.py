from fastapi import APIRouter

from src.config import settings
from src.schemas.api import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    dialect = "sqlite" if settings.sqlalchemy_database_url.startswith("sqlite") else "postgresql"
    return HealthResponse(status="ok", database=dialect)
