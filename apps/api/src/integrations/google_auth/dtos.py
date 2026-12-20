from dataclasses import dataclass


@dataclass(frozen=True)
class GoogleIdentityDto:
    sub: str
    email: str
    email_verified: bool
    display_name: str | None
    avatar_url: str | None
