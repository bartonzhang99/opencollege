from pydantic import EmailStr

from src.schemas.requests import ApiRequestModel


class ForgotPasswordRequest(ApiRequestModel):
    email: EmailStr
