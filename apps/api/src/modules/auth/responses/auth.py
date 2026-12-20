from typing import Literal

from pydantic import BaseModel

from src.modules.auth.responses.user import UserResponse


class AuthResponse(BaseModel):
    user: UserResponse
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
