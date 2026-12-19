from datetime import UTC, datetime
from pathlib import Path

import httpx

from kb_pipeline.hasher import content_hash
from kb_pipeline.models import FetchResult, SourceRecord


class Fetcher:
    def __init__(
        self,
        *,
        fixture_dir: Path | None = None,
        client: httpx.Client | None = None,
        timeout: float = 15,
    ) -> None:
        self._fixture_dir = fixture_dir
        self._client = client
        self._timeout = timeout

    def fetch(self, source: SourceRecord) -> FetchResult:
        body, status = self._read(source)
        return FetchResult(
            source_id=source.id,
            url=source.url,
            status_code=status,
            body=body,
            content_hash=content_hash(body) if status < 400 else "",
            fetched_at=datetime.now(UTC).replace(microsecond=0).isoformat(),
        )

    def _read(self, source: SourceRecord) -> tuple[str, int]:
        if self._fixture_dir is not None:
            path = self._fixture_dir / f"{source.id}.html"
            if path.exists():
                return path.read_text(encoding="utf-8"), 200
        client = self._client or httpx.Client(timeout=self._timeout, follow_redirects=True)
        close = self._client is None
        try:
            response = client.get(source.url)
            return response.text, response.status_code
        except httpx.HTTPError:
            return "", 599
        finally:
            if close:
                client.close()
