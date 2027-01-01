from src.config import settings
from src.shared.errors import DomainError
from src.shared.rate_limit import SlidingWindow


class CounselorRateLimitExceeded(DomainError):
    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(
            429,
            "Too many counselor requests. Retry later.",
            headers={"Retry-After": str(retry_after_seconds)},
        )


class CounselorRateLimitService:
    """Protects counselor endpoints from bursts."""

    def __init__(self) -> None:
        self._window = SlidingWindow()

    def check_counselor_rate_limit(self, key: str) -> None:
        retry_after = self._window.hit(
            key,
            [(settings.counselor_rate_limit_window_seconds, settings.counselor_rate_limit_requests)],
        )
        if retry_after is not None:
            raise CounselorRateLimitExceeded(retry_after)

    def reset(self) -> None:
        self._window.reset()
