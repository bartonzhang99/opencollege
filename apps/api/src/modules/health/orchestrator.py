from src.modules.health.dtos.health import DatabaseHealthDto
from src.modules.health.mappers.health import to_response
from src.modules.health.responses.health import HealthResponse
from src.modules.health.service import HealthService


class HealthOrchestrator:
    def __init__(self, health: HealthService) -> None:
        self._health = health

    async def check_api_health(self) -> HealthResponse:
        dto: DatabaseHealthDto = await self._health.check_database_health()
        return to_response(dto)
