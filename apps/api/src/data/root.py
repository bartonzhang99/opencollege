"""Resolve the shared school-data directory for local dev and the Render image."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path


class DataRootError(FileNotFoundError):
    """Raised when the modular data/ directory cannot be found."""


def _candidates() -> list[Path]:
    paths: list[Path] = []
    env = (os.environ.get("OPENCOLLEGE_DATA_DIR") or "").strip()
    if env:
        paths.append(Path(env))
    paths.append(Path("/app/data"))
    paths.append(Path.cwd() / "data")
    here = Path(__file__).resolve()
    for parent in here.parents:
        paths.append(parent / "data")
    unique: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        resolved = path if path.is_absolute() else (Path.cwd() / path)
        if resolved in seen:
            continue
        seen.add(resolved)
        unique.append(resolved)
    return unique


@lru_cache(maxsize=1)
def resolve_data_root() -> Path:
    for candidate in _candidates():
        overrides = candidate / "overrides"
        if (overrides / "universities").is_dir() and (overrides / "community-colleges").is_dir():
            return candidate.resolve()
    searched = ", ".join(str(path) for path in _candidates())
    raise DataRootError(f"could not find OpenCollege data directory; searched: {searched}")


def clear_data_root_cache() -> None:
    resolve_data_root.cache_clear()
