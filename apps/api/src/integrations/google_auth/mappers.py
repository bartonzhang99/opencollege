from collections.abc import Mapping

from src.integrations.google_auth.dtos import GoogleIdentityDto
from src.integrations.google_auth.exceptions import GoogleTokenVerificationError


def _optional_str(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped or None


def _email_verified(value: object) -> bool:
    if value is True:
        return True
    if isinstance(value, str) and value.strip().lower() == "true":
        return True
    return False


def to_google_identity(payload: Mapping[str, object]) -> GoogleIdentityDto:
    sub = payload.get("sub")
    email = payload.get("email")
    if not isinstance(sub, str) or not sub.strip():
        raise GoogleTokenVerificationError()
    if not isinstance(email, str) or not email.strip():
        raise GoogleTokenVerificationError()
    return GoogleIdentityDto(
        sub=sub.strip(),
        email=email.strip(),
        email_verified=_email_verified(payload.get("email_verified")),
        display_name=_optional_str(payload.get("name")),
        avatar_url=_optional_str(payload.get("picture")),
    )
