from pydantic import BaseModel, Field

from src.modules.auth.dtos.user import PreferredLocale


class GoogleLoginRequest(BaseModel):
    id_token: str = Field(min_length=1)
    claim_profile_id: str | None = Field(default=None, max_length=36)
    preferred_locale: PreferredLocale | None = None
