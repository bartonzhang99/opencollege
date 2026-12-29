from dataclasses import dataclass
from datetime import datetime
from typing import Literal

EmailCodePurpose = Literal["verify_email", "reset_password"]


@dataclass(frozen=True)
class EmailCodeDto:
    id: str
    user_id: str
    purpose: EmailCodePurpose
    code_hash: str
    expires_at: datetime
    attempts: int
    used_at: datetime | None
    created_at: datetime
