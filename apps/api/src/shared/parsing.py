"""Small conversions between stored values, requests and responses."""

import json
from datetime import date


def parse_string_list(raw: str | None) -> list[str]:
    """Read a JSON list from a text column. Anything unreadable counts as empty."""
    try:
        payload = json.loads(raw or "[]")
    except json.JSONDecodeError:
        return []
    return [item for item in payload if isinstance(item, str)] if isinstance(payload, list) else []


def iso_date(value: date | None) -> str | None:
    return value.isoformat() if value is not None else None


def required_text(value: str, label: str) -> str:
    """Trim text from a request, and refuse it when nothing is left."""
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{label} is required")
    return stripped
