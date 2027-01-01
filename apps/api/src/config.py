import logging
import secrets
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

SQLITE_FALLBACK_URL = "sqlite+aiosqlite:///./opencollege.db"
DEFAULT_CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"
logger = logging.getLogger(__name__)


def normalize_database_url(raw: str | None) -> str:
    """Return an async SQLAlchemy URL. Empty values fall back to local SQLite."""
    url = (raw or "").strip()
    if not url:
        return SQLITE_FALLBACK_URL
    if url.startswith("sqlite"):
        return url
    if url.startswith("postgres://"):
        url = "postgresql://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url.removeprefix("postgresql://")
    elif url.startswith("postgresql+psycopg://"):
        url = "postgresql+asyncpg://" + url.removeprefix("postgresql+psycopg://")
    elif url.startswith("postgresql+psycopg2://"):
        url = "postgresql+asyncpg://" + url.removeprefix("postgresql+psycopg2://")
    if not url.startswith("postgresql+asyncpg://"):
        return url

    parsed = urlparse(url)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    sslmode = query.pop("sslmode", None)
    query.pop("channel_binding", None)
    hostname = parsed.hostname or ""
    if sslmode and sslmode != "disable":
        query.setdefault("ssl", "require")
    elif hostname.endswith(".neon.tech"):
        query.setdefault("ssl", "require")
    return urlunparse(parsed._replace(query=urlencode(query)))


def parse_cors_origins(raw: str | None) -> list[str]:
    origins: list[str] = []
    for item in (raw or "").split(","):
        origin = item.strip().rstrip("/")
        if origin and origin not in origins:
            origins.append(origin)
    return origins


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    database_url: str = ""
    cors_origins_value: str = Field(
        default=DEFAULT_CORS_ORIGINS,
        validation_alias=AliasChoices("CORS_ORIGINS", "OPENCOLLEGE_CORS_ORIGINS", "cors_origins_value"),
    )
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    jwt_secret: str = Field(
        default="",
        validation_alias=AliasChoices("JWT_SECRET", "jwt_secret"),
    )
    jwt_access_token_expire_minutes: int = Field(
        default=30,
        validation_alias=AliasChoices(
            "JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
            "jwt_access_token_expire_minutes",
        ),
    )
    jwt_refresh_token_expire_days: int = Field(
        default=14,
        validation_alias=AliasChoices(
            "JWT_REFRESH_TOKEN_EXPIRE_DAYS",
            "jwt_refresh_token_expire_days",
        ),
    )
    google_client_id: str = Field(
        default="",
        validation_alias=AliasChoices("GOOGLE_CLIENT_ID", "google_client_id"),
    )
    resend_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("RESEND_API_KEY", "resend_api_key"),
    )
    resend_base_url: str = Field(
        default="https://api.resend.com",
        validation_alias=AliasChoices("RESEND_BASE_URL", "resend_base_url"),
    )
    email_from: str = Field(
        default="",
        validation_alias=AliasChoices("EMAIL_FROM", "email_from"),
    )
    # For local development: without a Resend key, print emails and their codes to the log.
    # Anyone who can read the log could then reset passwords, so never turn this on for a server.
    email_log_without_key: bool = Field(
        default=False,
        validation_alias=AliasChoices("EMAIL_LOG_WITHOUT_KEY", "email_log_without_key"),
    )
    # Emails with a code that one visitor can trigger. Zero turns a limit off.
    email_visitor_hourly_limit: int = Field(
        default=20,
        ge=0,
        validation_alias=AliasChoices("EMAIL_VISITOR_HOURLY_LIMIT", "email_visitor_hourly_limit"),
    )
    email_visitor_daily_limit: int = Field(
        default=40,
        ge=0,
        validation_alias=AliasChoices("EMAIL_VISITOR_DAILY_LIMIT", "email_visitor_daily_limit"),
    )
    # The header in which a trusted proxy puts the visitor's address. Leave empty without a proxy,
    # because visitors could then write it themselves.
    client_ip_header: str = Field(
        default="",
        validation_alias=AliasChoices("CLIENT_IP_HEADER", "client_ip_header"),
    )
    history_retention_days: int = Field(
        default=365,
        ge=1,
        le=3650,
        validation_alias=AliasChoices("HISTORY_RETENTION_DAYS", "history_retention_days"),
    )
    counselor_rate_limit_requests: int = Field(
        default=30,
        validation_alias=AliasChoices(
            "COUNSELOR_RATE_LIMIT_REQUESTS",
            "counselor_rate_limit_requests",
        ),
    )
    counselor_rate_limit_window_seconds: int = Field(
        default=60,
        validation_alias=AliasChoices(
            "COUNSELOR_RATE_LIMIT_WINDOW_SECONDS",
            "counselor_rate_limit_window_seconds",
        ),
    )

    @property
    def sqlalchemy_database_url(self) -> str:
        return normalize_database_url(self.database_url)

    @property
    def cors_origins(self) -> list[str]:
        return parse_cors_origins(self.cors_origins_value)


def _with_jwt_secret(loaded: Settings) -> Settings:
    if loaded.jwt_secret.strip():
        return loaded
    logger.warning(
        "JWT_SECRET is unset; using an ephemeral development secret. "
        "Set JWT_SECRET in production so tokens survive restarts."
    )
    return loaded.model_copy(update={"jwt_secret": secrets.token_urlsafe(48)})


settings = _with_jwt_secret(Settings())
