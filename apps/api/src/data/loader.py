"""Load cycle-versioned YAML overrides with in-memory caching."""

from __future__ import annotations

import json
from datetime import date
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


def _plan_name(name: dict[str, Any]) -> dict[str, str]:
    return {"en": str(name["en"]), "zh_Hans": str(name.get("zh-Hans") or name.get("zh_Hans"))}


def _deadline_parts(deadlines: list[dict[str, Any]], plans: set[str]) -> tuple[int | None, int | None]:
    for item in deadlines:
        if str(item.get("plan")) in plans:
            parsed = date.fromisoformat(str(item["date"]))
            return parsed.month, parsed.day
    return None, None


def _rebuild_explore(
    *,
    profile: dict[str, Any],
    explore: dict[str, Any] | None,
    deadlines: list[dict[str, Any]],
    tuition: float | None,
    tag_participates: bool,
) -> dict[str, Any] | None:
    if not isinstance(explore, dict):
        return None
    rebuilt = dict(explore)
    rebuilt["id"] = profile["slug"]
    rebuilt["slug"] = profile["slug"]
    rebuilt["name"] = profile["name"]
    rebuilt["city"] = profile["city"]
    rebuilt["state"] = profile["state"]
    rebuilt["deadlines"] = deadlines
    rebuilt["internationalTuitionUsd"] = tuition
    rebuilt["tagParticipates"] = tag_participates
    return rebuilt


def _rebuild_plan(
    *,
    profile: dict[str, Any],
    plan: dict[str, Any] | None,
    deadlines: list[dict[str, Any]],
    tag_participates: bool,
) -> dict[str, Any] | None:
    if not isinstance(plan, dict):
        return None
    rebuilt = dict(plan)
    rebuilt["id"] = profile["slug"]
    if "name" not in rebuilt:
        rebuilt["name"] = _plan_name(profile["name"])
    rebuilt["tag_participates"] = tag_participates
    early_month, early_day = _deadline_parts(deadlines, {"EA", "ED", "REA"})
    regular_month, regular_day = _deadline_parts(deadlines, {"RD", "UC"})
    rebuilt["early_month"] = early_month
    rebuilt["early_day"] = early_day
    rebuilt["regular_month"] = regular_month if regular_month is not None else 11
    rebuilt["regular_day"] = regular_day if regular_day is not None else 30
    return rebuilt


def _assemble_university(directory: Path) -> dict[str, Any]:
    profile = read_yaml(directory / "profile.yaml")
    admissions = _latest_admissions(directory) or {}
    transfer_path = directory / "transfer" / "articulation.yaml"
    transfer = read_yaml(transfer_path) if transfer_path.is_file() else {}
    sources = read_yaml(directory / "sources.yaml")
    official_urls = profile.get("official_urls") or {}
    deadlines = list(admissions.get("deadlines") or [])
    tag_participates = bool(transfer.get("tag_participates")) if isinstance(transfer, dict) else False
    explore = _rebuild_explore(
        profile=profile,
        explore=admissions.get("explore"),
        deadlines=deadlines,
        tuition=admissions.get("tuition_usd"),
        tag_participates=tag_participates,
    )
    plan = _rebuild_plan(
        profile=profile,
        plan=admissions.get("applicationPlan"),
        deadlines=deadlines,
        tag_participates=tag_participates,
    )
    return {
        "id": profile["slug"],
        "slug": profile["slug"],
        "name": profile["name"],
        "city": profile["city"],
        "state": profile["state"],
        "system": profile["system"],
        "officialUrl": official_urls.get("admissions") or official_urls.get("homepage"),
        "tagParticipates": tag_participates,
        "deadlines": deadlines,
        "surfaces": profile.get("surfaces") or {},
        "kbSources": sources.get("kbSources") or [],
        "explore": explore,
        "applicationPlan": plan,
        "transferTracker": transfer.get("transferTracker") if isinstance(transfer, dict) else None,
        "ipeds_unitid": profile.get("ipeds_unitid"),
        "verified_at": admissions.get("verified_at") or profile.get("verified_at"),
        "stale_after_days": admissions.get("stale_after_days") or profile.get("stale_after_days"),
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
    deadlines = list(profile.get("deadlines") or [])
    explore = _rebuild_explore(
        profile=profile,
        explore=profile.get("explore"),
        deadlines=deadlines,
        tuition=None,
        tag_participates=False,
    )
    plan = profile.get("applicationPlan")
    if isinstance(plan, dict):
        plan = dict(plan)
        plan["id"] = profile["slug"]
        if "name" not in plan:
            plan["name"] = _plan_name(profile["name"])
    transfer_tracker = profile.get("transferTracker")
    if isinstance(transfer_tracker, dict):
        transfer_tracker = dict(transfer_tracker)
        transfer_tracker["name"] = _plan_name(profile["name"])
        transfer_tracker["city"] = profile["city"]
        transfer_tracker["unit_system"] = profile.get("unit_system")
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
        "explore": explore,
        "applicationPlan": plan,
        "transferTracker": transfer_tracker,
        "articulation": transfer.get("articulation") or {},
        "ipeds_unitid": profile.get("ipeds_unitid"),
        "verified_at": profile.get("verified_at"),
        "stale_after_days": profile.get("stale_after_days"),
        "profile": profile,
        "transfer": transfer,
        "sources": sources,
        "deadlines": deadlines,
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


def override_content_hash() -> str:
    import hashlib

    root = resolve_data_root() / "overrides"
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.is_file():
            digest.update(str(path.relative_to(root)).encode("utf-8"))
            digest.update(path.read_bytes())
    return digest.hexdigest()


def clear_loader_cache() -> None:
    load_order.cache_clear()
    load_shared.cache_clear()
    load_universities.cache_clear()
    load_community_colleges.cache_clear()
