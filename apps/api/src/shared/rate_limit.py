import math
import threading
import time
from collections import deque
from collections.abc import Sequence

CLEANUP_SECONDS = 60


class SlidingWindow:
    """Counts recent requests per key, in the memory of this server. A restart clears the counts."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()
        self._next_cleanup = 0.0
        # The longest window of any call, so that a call with shorter ones forgets nothing too early.
        self._longest = 0

    def hit(self, key: str, limits: Sequence[tuple[int, int]]) -> int | None:
        """Count one request, or return the seconds to wait when a limit is reached.

        Each limit is (window in seconds, requests allowed in it). A zero in either turns it off.
        """
        active = [(window, allowed) for window, allowed in limits if window > 0 and allowed > 0]
        if not active:
            return None
        now = time.monotonic()
        with self._lock:
            self._longest = max(self._longest, *(window for window, _ in active))
            oldest = now - self._longest
            self._forget_before(oldest, now)
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= oldest:
                hits.popleft()
            waits = [hits[-allowed] + window - now for window, allowed in active if len(hits) >= allowed]
            wait = max(waits, default=0.0)
            if wait > 0:
                return math.ceil(wait)
            hits.append(now)
            return None

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def _forget_before(self, cutoff: float, now: float) -> None:
        """Drop idle keys now and then, so that memory doesn't grow with every visitor."""
        if now < self._next_cleanup:
            return
        self._next_cleanup = now + CLEANUP_SECONDS
        for key in [key for key, hits in self._hits.items() if not hits or hits[-1] <= cutoff]:
            del self._hits[key]
