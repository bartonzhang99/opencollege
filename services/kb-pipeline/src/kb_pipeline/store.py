import json
import os
import tempfile
from pathlib import Path

from kb_pipeline.models import VerifiedFact
from kb_pipeline.safety import resolve_under_root


class KnowledgeStore:
    def __init__(self, path: Path, *, root: Path | None = None) -> None:
        store_root = (root or path.parent).resolve()
        self._path = resolve_under_root(store_root, path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._write({"hashes": {}, "facts": []})

    def previous_hash(self, source_id: str) -> str | None:
        data = self._read()
        value = data["hashes"].get(source_id)
        return value if isinstance(value, str) else None

    def remember_hash(self, source_id: str, digest: str) -> None:
        data = self._read()
        data["hashes"][source_id] = digest
        self._write(data)

    def upsert(self, fact: VerifiedFact) -> None:
        data = self._read()
        key = (
            fact.fact.source_id,
            fact.fact.cycle_year,
            fact.fact.field,
        )
        remaining = [
            item
            for item in data["facts"]
            if (item["source_id"], item["cycle_year"], item["field"]) != key
        ]
        remaining.append(
            {
                "source_id": fact.fact.source_id,
                "source_url": fact.fact.source_url,
                "cycle_year": fact.fact.cycle_year,
                "field": fact.fact.field,
                "value": fact.fact.value,
                "snippet": fact.fact.snippet,
                "confidence": fact.fact.confidence,
                "publish_state": fact.publish_state,
            }
        )
        data["facts"] = remaining
        self._write(data)

    def facts(self) -> list[dict[str, object]]:
        return list(self._read()["facts"])

    def _read(self) -> dict[str, object]:
        return json.loads(self._path.read_text(encoding="utf-8"))

    def _write(self, data: dict[str, object]) -> None:
        payload = json.dumps(data, indent=2)
        directory = self._path.parent
        fd, tmp_name = tempfile.mkstemp(
            dir=directory,
            prefix=f".{self._path.name}.",
            suffix=".tmp",
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_name, self._path)
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise
