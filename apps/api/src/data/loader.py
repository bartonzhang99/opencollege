"""Load modular university and community-college manifests with in-memory caching."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from src.data.root import resolve_data_root


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_order() -> dict[str, list[str]]:
    payload = _read_json(resolve_data_root() / "shared" / "order.json")
    if not isinstance(payload, dict):
        raise ValueError("data/shared/order.json must be an object")
    return {key: list(value) for key, value in payload.items()}


@lru_cache(maxsize=1)
def load_shared(name: str) -> Any:
    return _read_json(resolve_data_root() / "shared" / name)


@lru_cache(maxsize=1)
def load_universities() -> dict[str, dict[str, Any]]:
    root = resolve_data_root() / "universities"
    records: dict[str, dict[str, Any]] = {}
    for path in sorted(root.glob("*.json")):
        payload = _read_json(path)
        records[str(payload["id"])] = payload
    return records


@lru_cache(maxsize=1)
def load_community_colleges() -> dict[str, dict[str, Any]]:
    root = resolve_data_root() / "community-colleges"
    records: dict[str, dict[str, Any]] = {}
    for path in sorted(root.glob("*.json")):
        payload = _read_json(path)
        records[str(payload["id"])] = payload
    return records


def ordered_universities(order_key: str) -> list[dict[str, Any]]:
    records = load_universities()
    return [records[school_id] for school_id in load_order()[order_key]]


def ordered_colleges(order_key: str) -> list[dict[str, Any]]:
    records = load_community_colleges()
    return [records[college_id] for college_id in load_order()[order_key]]


def clear_loader_cache() -> None:
    load_order.cache_clear()
    load_shared.cache_clear()
    load_universities.cache_clear()
    load_community_colleges.cache_clear()
