from dataclasses import dataclass

from src.modules.auth.dtos.user import UserDto


@dataclass(frozen=True)
class TokenPairDto:
    user: UserDto
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
