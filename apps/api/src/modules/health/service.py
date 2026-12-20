from src.config import settings
from src.modules.health.dtos.health import DatabaseHealthDto
from src.modules.health.mappers.health import to_dto
from src.modules.health.repository import HealthRepository


class HealthService:
    def __init__(self, repository: HealthRepository) -> None:
        self._repository = repository

    async def check_database_health(self) -> DatabaseHealthDto:
        dialect = "sqlite" if settings.sqlalchemy_database_url.startswith("sqlite") else "postgresql"
        try:
            reachable = await self._repository.ping_database()
        except Exception:
            return to_dto(reachable=False, dialect=dialect)
        return to_dto(reachable=reachable, dialect=dialect)
