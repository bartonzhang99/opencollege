"""Discover KB sources from cycle-versioned YAML overrides."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from kb_pipeline.models import SourceRecord
from kb_pipeline.paths import resolve_data_root


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _as_source(payload: dict[str, Any]) -> SourceRecord:
    return SourceRecord(
        id=str(payload["id"]),
        name=str(payload["name"]),
        url=str(payload["url"]),
        cycle_year=str(payload.get("cycleYear") or payload.get("cycle_year")),
        kind=payload["kind"],
    )


@lru_cache(maxsize=1)
def _manifest_index() -> tuple[list[SourceRecord], dict[str, list[str]]]:
    root = resolve_data_root()
    sources: list[SourceRecord] = []
    seen: set[str] = set()
    school_sources: dict[str, list[str]] = {}

    def add(record: SourceRecord) -> None:
        if record.id in seen:
            return
        seen.add(record.id)
        sources.append(record)

    for item in _read_json(root / "shared" / "system-sources.json"):
        add(_as_source(item))

    for folder in ("universities", "community-colleges"):
        override_root = root / "overrides" / folder
        for directory in sorted(path for path in override_root.iterdir() if path.is_dir()):
            sources_path = directory / "sources.yaml"
            if not sources_path.is_file():
                continue
            manifest = _read_yaml(sources_path) or {}
            school_id = directory.name
            ids: list[str] = []
            for item in manifest.get("kbSources") or []:
                record = _as_source(item)
                add(record)
                ids.append(record.id)
            school_sources[school_id] = ids
            school_sources[school_id.replace("-", "")] = ids
    return sources, school_sources


def discover_sources() -> list[SourceRecord]:
    sources, _ = _manifest_index()
    return list(sources)


def source_ids_for_school(school: str) -> list[str]:
    _, school_sources = _manifest_index()
    if school in school_sources:
        return list(school_sources[school])
    sources, _ = _manifest_index()
    if any(source.id == school for source in sources):
        return [school]
    raise KeyError(school)


def clear_source_cache() -> None:
    _manifest_index.cache_clear()
