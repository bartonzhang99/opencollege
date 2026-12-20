from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urljoin

import httpx

from kb_pipeline.hasher import content_hash
from kb_pipeline.models import FetchResult, SourceRecord
from kb_pipeline.safety import (
    MAX_REDIRECTS,
    PathTraversalError,
    UnsafeUrlError,
    assert_safe_fetch_url,
    resolve_under_root,
    safe_source_filename,
)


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
        try:
            body, status = self._read(source)
        except (UnsafeUrlError, PathTraversalError, httpx.HTTPError):
            body, status = "", 599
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
            path = resolve_under_root(self._fixture_dir, safe_source_filename(source.id))
            if path.exists():
                return path.read_text(encoding="utf-8"), 200
            return "", 599
        assert_safe_fetch_url(source.url)
        client = self._client or httpx.Client(timeout=self._timeout, follow_redirects=False)
        close = self._client is None
        try:
            return self._get_with_safe_redirects(client, source.url)
        finally:
            if close:
                client.close()

    def _get_with_safe_redirects(self, client: httpx.Client, url: str) -> tuple[str, int]:
        current = url
        for _ in range(MAX_REDIRECTS + 1):
            assert_safe_fetch_url(current)
            response = client.get(current, follow_redirects=False)
            if response.is_redirect:
                location = response.headers.get("location")
                if not location:
                    return "", 599
                current = urljoin(current, location)
                continue
            return response.text, response.status_code
        return "", 599
