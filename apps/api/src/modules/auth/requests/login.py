from pydantic import EmailStr, Field

from src.schemas.requests import ApiRequestModel


class LoginRequest(ApiRequestModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    claim_profile_id: str | None = Field(default=None, max_length=36)
