from pydantic import EmailStr, Field

from src.modules.auth.requests.verify_email import EmailCodeField
from src.schemas.requests import ApiRequestModel


class ResetPasswordRequest(ApiRequestModel):
    email: EmailStr
    code: EmailCodeField
    new_password: str = Field(min_length=8, max_length=128)
    claim_profile_id: str | None = Field(default=None, max_length=36)
