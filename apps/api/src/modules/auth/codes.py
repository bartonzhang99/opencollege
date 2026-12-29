import hashlib
import hmac
import secrets

from src.config import settings
from src.modules.auth.dtos.email_code import EmailCodePurpose


def create_email_code() -> str:
    return f"{secrets.randbelow(100_000_000):08d}"


def hash_email_code(code: str, *, user_id: str, purpose: EmailCodePurpose) -> str:
    """Keyed with the server's secret, because a plain hash of 8 digits is easy to reverse."""
    message = f"{purpose}:{user_id}:{code}".encode()
    return hmac.new(settings.jwt_secret.encode(), message, hashlib.sha256).hexdigest()
