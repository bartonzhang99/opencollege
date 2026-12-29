"""Write the API contract that the frontend checks its schemas against.

Run from apps/api: python -m src.openapi_snapshot
"""

import json
from pathlib import Path

from src.main import app

SNAPSHOT_PATH = Path(__file__).resolve().parents[3] / "packages" / "api-client" / "openapi.json"


def render_openapi() -> str:
    return json.dumps(app.openapi(), indent=1, sort_keys=True, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    SNAPSHOT_PATH.write_text(render_openapi(), encoding="utf-8")
    print(f"Wrote {SNAPSHOT_PATH}")
