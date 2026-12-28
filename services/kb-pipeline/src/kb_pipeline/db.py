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
    scheme, separator, rest = url.partition("://")
    if scheme != "postgres" and scheme.partition("+")[0] != "postgresql":
        return url
    # Name the driver: requirements.txt installs psycopg 3, but SQLAlchemy defaults to psycopg2.
    url = f"postgresql+psycopg{separator}{rest}"
    parsed = urlparse(url)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    sslmode = query.get("sslmode")
    hostname = parsed.hostname or ""
    if sslmode and sslmode != "disable":
        query.setdefault("sslmode", "require")
    elif hostname.endswith(".neon.tech"):
        query.setdefault("sslmode", "require")
    return urlunparse(parsed._replace(query=urlencode(query)))
