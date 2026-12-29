from typing import Annotated

from pydantic import Field

from src.schemas.requests import ApiRequestModel

EmailCodeField = Annotated[str, Field(min_length=6, max_length=6, pattern=r"^[0-9]{6}$")]


class VerifyEmailRequest(ApiRequestModel):
    code: EmailCodeField
