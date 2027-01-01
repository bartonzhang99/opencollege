from typing import Annotated

from pydantic import Field

from src.schemas.requests import ApiRequestModel

EmailCodeField = Annotated[str, Field(min_length=8, max_length=8, pattern=r"^[0-9]{8}$")]


class VerifyEmailRequest(ApiRequestModel):
    code: EmailCodeField
