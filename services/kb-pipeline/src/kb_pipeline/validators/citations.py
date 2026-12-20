"""Citation URL checks for official .edu, .gov, and ASSIST sources."""

from __future__ import annotations

from urllib.parse import urlparse

ALLOWED_HOST_SUFFIXES = (
    ".edu",
    ".gov",
    "assist.org",
    "mitadmissions.org",
    "commonapp.org",
    "ets.org",
)


def citation_url_error(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        return f"citation URL must use https: {url}"
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host:
        return f"citation URL is missing a hostname: {url}"
    if host == "assist.org" or host.endswith(".assist.org"):
        return None
    if any(host == suffix or host.endswith(suffix) for suffix in ALLOWED_HOST_SUFFIXES):
        return None
    return f"citation URL is not an official .edu/.gov/assist.org host: {url}"
