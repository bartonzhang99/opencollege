"""In-process serving cache hydrated from the published Gold release."""

from __future__ import annotations

from typing import Any

_CACHE: dict[str, Any] | None = None


def set_gold_serving_cache(payload: dict[str, Any] | None) -> None:
    global _CACHE
    _CACHE = payload


def get_gold_serving_cache() -> dict[str, Any] | None:
    return _CACHE


def gold_list(key: str, fallback: list[Any]) -> list[Any]:
    cache = get_gold_serving_cache()
    if cache is None:
        return fallback
    value = cache.get(key)
    return list(value) if isinstance(value, list) else fallback


def gold_map(key: str, fallback: dict[Any, Any]) -> dict[Any, Any]:
    cache = get_gold_serving_cache()
    if cache is None:
        return fallback
    value = cache.get(key)
    return dict(value) if isinstance(value, dict) else fallback
