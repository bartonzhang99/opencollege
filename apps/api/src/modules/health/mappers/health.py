from src.modules.health.dtos.health import DatabaseHealthDto
from src.modules.health.responses.health import HealthResponse


def to_dto(*, reachable: bool, dialect: str) -> DatabaseHealthDto:
    return DatabaseHealthDto(
        reachable=reachable,
        dialect=dialect if reachable else "unavailable",
        status="ok" if reachable else "error",
    )


def to_response(dto: DatabaseHealthDto) -> HealthResponse:
    return HealthResponse(status=dto.status, database=dto.dialect)
