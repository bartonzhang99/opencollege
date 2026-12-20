from typing import Protocol

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2 import id_token

from src.integrations.google_auth.dtos import GoogleIdentityDto
from src.integrations.google_auth.exceptions import (
    GoogleAuthNotConfiguredError,
    GoogleTokenVerificationError,
)
from src.integrations.google_auth.mappers import to_google_identity


class GoogleAuthVerifier(Protocol):
    def verify_id_token(self, token: str) -> GoogleIdentityDto: ...


class GoogleAuthWrapper:
    def __init__(self, client_id: str) -> None:
        self._client_id = client_id.strip()

    def verify_id_token(self, token: str) -> GoogleIdentityDto:
        if not self._client_id:
            raise GoogleAuthNotConfiguredError()
        try:
            payload = id_token.verify_oauth2_token(
                token,
                GoogleAuthRequest(),
                self._client_id,
            )
        except (GoogleAuthError, ValueError) as exc:
            raise GoogleTokenVerificationError() from exc
        except Exception as exc:
            raise GoogleTokenVerificationError() from exc
        if not isinstance(payload, dict):
            raise GoogleTokenVerificationError()
        return to_google_identity(payload)
