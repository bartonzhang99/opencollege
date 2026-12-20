from pydantic import EmailStr, Field

from src.modules.auth.dtos.user import PreferredLocale
from src.schemas.requests import ApiRequestModel


class RegisterRequest(ApiRequestModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=120)
    preferred_locale: PreferredLocale | None = None
    claim_profile_id: str | None = Field(default=None, max_length=36)
