"""Load cycle-versioned YAML overrides with in-memory caching."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from src.data.root import resolve_data_root
from src.data.yaml_io import read_yaml


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _latest_admissions(directory: Path) -> dict[str, Any] | None:
    admissions_dir = directory / "admissions"
    if not admissions_dir.is_dir():
        return None
    files = sorted(admissions_dir.glob("*.yaml"))
    if not files:
        return None
    payload = read_yaml(files[-1])
    return payload if isinstance(payload, dict) else None


def _assemble_university(directory: Path) -> dict[str, Any]:
    profile = read_yaml(directory / "profile.yaml")
    admissions = _latest_admissions(directory) or {}
    transfer_path = directory / "transfer" / "articulation.yaml"
    transfer = read_yaml(transfer_path) if transfer_path.is_file() else {}
    sources = read_yaml(directory / "sources.yaml")
    official_urls = profile.get("official_urls") or {}
    return {
        "id": profile["slug"],
        "slug": profile["slug"],
        "name": profile["name"],
        "city": profile["city"],
        "state": profile["state"],
        "system": profile["system"],
        "officialUrl": official_urls.get("admissions") or official_urls.get("homepage"),
        "tagParticipates": admissions.get("tag_participates"),
        "deadlines": admissions.get("deadlines") or [],
        "surfaces": profile.get("surfaces") or {},
        "kbSources": sources.get("kbSources") or [],
        "explore": admissions.get("explore"),
        "applicationPlan": admissions.get("applicationPlan"),
        "transferTracker": transfer.get("transferTracker") if isinstance(transfer, dict) else None,
        "ipeds_unitid": profile.get("ipeds_unitid"),
        "profile": profile,
        "admissions": admissions,
        "transfer": transfer,
        "sources": sources,
    }


def _assemble_college(directory: Path) -> dict[str, Any]:
    profile = read_yaml(directory / "profile.yaml")
    transfer = read_yaml(directory / "transfer" / "articulation.yaml")
    sources_path = directory / "sources.yaml"
    sources = read_yaml(sources_path) if sources_path.is_file() else {"kbSources": []}
    official_urls = profile.get("official_urls") or {}
    return {
        "id": profile["slug"],
        "slug": profile["slug"],
        "name": profile["name"],
        "city": profile["city"],
        "state": profile["state"],
        "unitSystem": profile.get("unit_system"),
        "calendarSystem": profile.get("calendar_system"),
        "officialUrl": official_urls.get("homepage"),
        "assistUrl": official_urls.get("assist") or "https://assist.org/",
        "surfaces": profile.get("surfaces") or {},
        "kbSources": sources.get("kbSources") or [],
        "explore": profile.get("explore"),
        "applicationPlan": profile.get("applicationPlan"),
        "transferTracker": profile.get("transferTracker"),
        "articulation": transfer.get("articulation") or {},
        "ipeds_unitid": profile.get("ipeds_unitid"),
        "profile": profile,
        "transfer": transfer,
        "sources": sources,
    }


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
    root = resolve_data_root() / "overrides" / "universities"
    records: dict[str, dict[str, Any]] = {}
    for directory in sorted(path for path in root.iterdir() if path.is_dir()):
        payload = _assemble_university(directory)
        records[str(payload["id"])] = payload
    return records


@lru_cache(maxsize=1)
def load_community_colleges() -> dict[str, dict[str, Any]]:
    root = resolve_data_root() / "overrides" / "community-colleges"
    records: dict[str, dict[str, Any]] = {}
    for directory in sorted(path for path in root.iterdir() if path.is_dir()):
        payload = _assemble_college(directory)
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
