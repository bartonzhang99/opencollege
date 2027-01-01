"""Citation URL checks for official .edu, .gov, and ASSIST sources."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import parse_qs, urlparse

from kb_pipeline.safety import is_assist_host

ASSIST_HOME = "https://assist.org/"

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
    if is_assist_host(host):
        return None
    if any(host == suffix or host.endswith(suffix) for suffix in ALLOWED_HOST_SUFFIXES):
        return None
    return f"citation URL is not an official .edu/.gov/assist.org host: {url}"


def is_agreement_url(url: str) -> bool:
    """Say whether a URL has the form of one ASSIST agreement. It does not open the page."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in {"assist.org", "www.assist.org"}:
        return False
    if re.fullmatch(r"/transfer/report/\d+", parsed.path):
        return True
    if parsed.path != "/transfer/results":
        return False
    query = parse_qs(parsed.query)
    year, sending, receiving, key = (
        query.get(name, [""])[0] for name in ("year", "institution", "agreement", "viewByKey")
    )
    if not (year.isdigit() and sending.isdigit() and receiving.isdigit()):
        return False
    # The key names the major: "<year>/<institution>/to/<agreement>/Major/<id>".
    return re.fullmatch(rf"{year}/{sending}/to/{receiving}/Major/[0-9a-fA-F-]+", key) is not None


def agreement_citation_error(citation: Any, targets: list[str]) -> str | None:
    """Check that a transfer record links to its agreement, or says that it is unverified."""
    if not isinstance(citation, dict):
        return "the citation is missing"
    url = str(citation.get("sourceUrl") or "")
    status = citation.get("agreementStatus")
    if status == "unverified":
        return None if url == ASSIST_HOME else f"an unverified record must cite {ASSIST_HOME}, not {url}"
    if status != "linked":
        return "agreementStatus must be linked or unverified"
    if not is_agreement_url(url):
        return f"a linked record must cite one ASSIST agreement, not {url}"
    if len(targets) != 1:
        return "a linked record must name exactly one target school, because an agreement covers one campus"
    return None


def is_assist_citation(citation: Any) -> bool:
    return isinstance(citation, dict) and is_assist_host(urlparse(str(citation.get("sourceUrl") or "")).hostname or "")
