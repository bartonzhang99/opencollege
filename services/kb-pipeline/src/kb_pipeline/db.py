"""Normalize DATABASE_URL values for pipeline SQLAlchemy engines."""

from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

SQLITE_FALLBACK = "sqlite:///./data/platform.db"


def normalize_pipeline_database_url(raw: str | None) -> str:
    url = (raw or "").strip()
    if not url:
        return SQLITE_FALLBACK
    if url.startswith("sqlite+aiosqlite://"):
        return "sqlite://" + url.removeprefix("sqlite+aiosqlite://")
    if url.startswith("sqlite"):
        return url
    if url.startswith("postgres://"):
        url = "postgresql://" + url.removeprefix("postgres://")
    if url.startswith("postgresql+asyncpg://"):
        url = "postgresql://" + url.removeprefix("postgresql+asyncpg://")
    elif url.startswith("postgresql+psycopg2://"):
        url = "postgresql://" + url.removeprefix("postgresql+psycopg2://")
    elif url.startswith("postgresql+psycopg://"):
        url = "postgresql://" + url.removeprefix("postgresql+psycopg://")
    if not url.startswith("postgresql://"):
        return url
    parsed = urlparse(url)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    sslmode = query.get("sslmode")
    hostname = parsed.hostname or ""
    if sslmode and sslmode != "disable":
        query.setdefault("sslmode", "require")
    elif hostname.endswith(".neon.tech"):
        query.setdefault("sslmode", "require")
    return urlunparse(parsed._replace(query=urlencode(query)))
