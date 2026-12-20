from src.modules.auth.dtos.session import TokenPairDto
from src.modules.auth.mappers import user as user_mapper
from src.modules.auth.responses.auth import AuthResponse
from src.modules.auth.responses.token_refresh import TokenRefreshResponse


def to_response(dto: TokenPairDto, *, profile_id: str | None) -> AuthResponse:
    return AuthResponse(
        user=user_mapper.to_response(dto.user, profile_id=profile_id),
        access_token=dto.access_token,
        refresh_token=dto.refresh_token,
        token_type="bearer",
    )


def to_refresh_response(dto: TokenPairDto) -> TokenRefreshResponse:
    return TokenRefreshResponse(
        access_token=dto.access_token,
        refresh_token=dto.refresh_token,
        token_type="bearer",
    )
