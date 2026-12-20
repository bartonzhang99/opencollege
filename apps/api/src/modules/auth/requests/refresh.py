from pydantic import Field

from src.schemas.requests import ApiRequestModel


class RefreshRequest(ApiRequestModel):
    refresh_token: str = Field(min_length=16, max_length=512)
