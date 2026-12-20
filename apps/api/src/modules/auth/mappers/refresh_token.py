from src.modules.auth.dtos.refresh_token import RefreshTokenDto
from src.modules.auth.models.refresh_token import RefreshToken


def to_dto(entity: RefreshToken) -> RefreshTokenDto:
    return RefreshTokenDto(
        id=entity.id,
        user_id=entity.user_id,
        token_hash=entity.token_hash,
        expires_at=entity.expires_at,
        revoked_at=entity.revoked_at,
        created_at=entity.created_at,
    )


def to_dtos(entities: list[RefreshToken]) -> list[RefreshTokenDto]:
    return [to_dto(entity) for entity in entities]


def to_entity(dto: RefreshTokenDto) -> RefreshToken:
    return RefreshToken(
        id=dto.id,
        user_id=dto.user_id,
        token_hash=dto.token_hash,
        expires_at=dto.expires_at,
        revoked_at=dto.revoked_at,
        created_at=dto.created_at,
    )
