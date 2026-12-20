from pydantic import BaseModel, ConfigDict


class ApiRequestModel(BaseModel):
    """Inbound HTTP schema that rejects NaN and infinities with a validation error."""

    model_config = ConfigDict(allow_inf_nan=False)
