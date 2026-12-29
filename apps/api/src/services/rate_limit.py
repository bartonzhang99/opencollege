import math
import threading
import time
from collections import defaultdict, deque

from src.config import settings
from src.shared.errors import DomainError


class CounselorRateLimitExceeded(DomainError):
    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(
            429,
            "Too many counselor requests. Retry later.",
            headers={"Retry-After": str(retry_after_seconds)},
        )


class CounselorRateLimitService:
    """In-memory sliding window that protects counselor endpoints from bursts."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check_counselor_rate_limit(self, key: str) -> None:
        max_requests = settings.counselor_rate_limit_requests
        window_seconds = settings.counselor_rate_limit_window_seconds
        if max_requests <= 0 or window_seconds <= 0:
            return

        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            cutoff = now - window_seconds
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= max_requests:
                retry_after = max(1, math.ceil(window_seconds - (now - hits[0])))
                raise CounselorRateLimitExceeded(retry_after)
            hits.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
