from collections.abc import Mapping
from typing import Any


class DomainError(Exception):
    """An expected failure. `src/main.py` turns it into the HTTP answer, so controllers let it pass."""

    def __init__(self, status_code: int, detail: Any, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.headers = headers
