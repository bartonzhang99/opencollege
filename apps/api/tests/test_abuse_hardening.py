import json
from collections.abc import AsyncIterator

import pytest
from httpx import AsyncClient

from src.api.deps import counselor_rate_limit_service, health_repo
from src.config import normalize_database_url, settings
from src.main import app
from src.middleware.body_size import MAX_REQUEST_BODY_BYTES, RequestBodySizeLimitMiddleware


UNDERGRAD_PROFILE = {
    "track": "undergrad",
    "currentGrade": 11,
    "gpa": 3.86,
    "intendedMajor": "computer-science",
    "english": {"kind": "toefl", "score": 108},
    "annualBudgetUsd": 80000,
    "targetSchoolIds": ["stanford", "uc-berkeley"],
}

CC_TRANSFER_PROFILE = {
    "track": "cc_transfer",
    "collegeId": "de-anza",
    "gpa": 3.7,
    "majorGpa": 3.8,
    "completedUnits": 48,
    "completedCourseCodes": ["MATH 1A", "CIS 22A"],
    "intendedMajor": "computer-science",
    "targetSchoolIds": ["uc-berkeley", "uc-davis"],
}

TRANSFER_PROGRESS = {
    "cc_id": "de-anza",
    "major_slug": "computer-science",
    "target_school_ids": ["uc-berkeley", "uc-davis"],
    "current_gpa": 3.45,
    "completed_transferable_units": 50,
}


def _raw_json(payload: dict[str, object], **replacements: str) -> str:
    encoded = json.dumps(payload)
    for key, token in replacements.items():
        encoded = encoded.replace(json.dumps(payload[key]), token, 1)
    return encoded


@pytest.mark.asyncio
@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity"])
async def test_non_finite_profile_floats_return_422(client: AsyncClient, token: str) -> None:
    roadmap = await client.post(
        "/api/roadmap",
        content=_raw_json(UNDERGRAD_PROFILE, annualBudgetUsd=token),
        headers={"content-type": "application/json"},
    )
    assert roadmap.status_code == 422

    gpa = await client.post(
        "/api/profiles",
        content=_raw_json(CC_TRANSFER_PROFILE, gpa=token),
        headers={"content-type": "application/json"},
    )
    assert gpa.status_code == 422

    counselor_profile = _raw_json(CC_TRANSFER_PROFILE, completedUnits=token)
    counselor = await client.post(
        "/api/counselor/chat",
        content=f'{{"message":"What is TAG?","locale":"en","profile":{counselor_profile}}}',
        headers={"content-type": "application/json"},
    )
    assert counselor.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity"])
async def test_non_finite_transfer_tracker_floats_return_422(client: AsyncClient, token: str) -> None:
    gpa = await client.put(
        "/api/transfer-tracker/progress",
        content=_raw_json(TRANSFER_PROGRESS, current_gpa=token),
        headers={"content-type": "application/json"},
    )
    assert gpa.status_code == 422

    units = await client.put(
        "/api/transfer-tracker/progress",
        content=_raw_json(TRANSFER_PROGRESS, completed_transferable_units=token),
        headers={"content-type": "application/json"},
    )
    assert units.status_code == 422


@pytest.mark.asyncio
async def test_request_body_over_256_kib_returns_413(client: AsyncClient) -> None:
    oversized = b'{"message":"' + (b"a" * (MAX_REQUEST_BODY_BYTES + 1)) + b'","locale":"en"}'
    response = await client.post(
        "/api/counselor/chat",
        content=oversized,
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["detail"] == "Payload Too Large"


@pytest.mark.asyncio
async def test_chunked_request_body_over_256_kib_returns_413() -> None:
    async def inner_app(scope, receive, send) -> None:  # noqa: ANN001
        raise AssertionError("oversized chunked bodies must not reach the app")

    middleware = RequestBodySizeLimitMiddleware(inner_app)
    chunks = [
        b"a" * 100_000,
        b"b" * 100_000,
        b"c" * (MAX_REQUEST_BODY_BYTES - 150_000),
    ]
    inbox: AsyncIterator[dict[str, object]] | None = None

    async def receive() -> dict[str, object]:
        nonlocal inbox
        if inbox is None:
            async def generate() -> AsyncIterator[dict[str, object]]:
                for index, chunk in enumerate(chunks):
                    yield {
                        "type": "http.request",
                        "body": chunk,
                        "more_body": index < len(chunks) - 1,
                    }

            inbox = generate()
        return await inbox.__anext__()

    messages: list[dict[str, object]] = []

    async def send(message: dict[str, object]) -> None:
        messages.append(message)

    await middleware(
        {"type": "http", "headers": [], "method": "POST", "path": "/api/counselor/chat"},
        receive,
        send,
    )
    assert messages[0]["status"] == 413


@pytest.mark.asyncio
async def test_chunked_request_body_under_limit_reaches_app() -> None:
    seen: dict[str, bytes] = {}

    async def inner_app(scope, receive, send) -> None:  # noqa: ANN001
        body = bytearray()
        while True:
            message = await receive()
            body.extend(message.get("body", b""))
            if not message.get("more_body", False):
                break
        seen["body"] = bytes(body)
        await send({"type": "http.response.start", "status": 204, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    middleware = RequestBodySizeLimitMiddleware(inner_app)
    payload = b'{"ok":true}'
    inbox: AsyncIterator[dict[str, object]] | None = None

    async def receive() -> dict[str, object]:
        nonlocal inbox
        if inbox is None:
            async def generate() -> AsyncIterator[dict[str, object]]:
                yield {"type": "http.request", "body": payload[:4], "more_body": True}
                yield {"type": "http.request", "body": payload[4:], "more_body": False}

            inbox = generate()
        return await inbox.__anext__()

    messages: list[dict[str, object]] = []

    async def send(message: dict[str, object]) -> None:
        messages.append(message)

    await middleware(
        {"type": "http", "headers": [], "method": "POST", "path": "/health"},
        receive,
        send,
    )
    assert seen["body"] == payload
    assert messages[0]["status"] == 204


@pytest.mark.asyncio
async def test_counselor_rate_limit_returns_429_with_retry_after(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "counselor_rate_limit_requests", 2)
    monkeypatch.setattr(settings, "counselor_rate_limit_window_seconds", 60)
    counselor_rate_limit_service().reset()
    headers = {"X-Anonymous-Id": "rate-limit-device"}
    payload = {"message": "What is on the F-1 visa checklist?", "locale": "en"}

    first = await client.post("/api/counselor/chat", json=payload, headers=headers)
    second = await client.post("/api/counselor/stream", json=payload, headers=headers)
    blocked = await client.post("/api/counselor/chat", json=payload, headers=headers)

    assert first.status_code == 200
    assert second.status_code == 200
    assert blocked.status_code == 429
    assert blocked.headers["retry-after"]
    assert int(blocked.headers["retry-after"]) >= 1


@pytest.mark.asyncio
async def test_health_reports_live_database(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "sqlite"


@pytest.mark.asyncio
async def test_health_returns_503_when_database_is_unreachable(client: AsyncClient) -> None:
    class BrokenHealthRepository:
        async def ping_database(self) -> bool:
            raise RuntimeError("database unreachable")

    app.dependency_overrides[health_repo] = lambda: BrokenHealthRepository()
    try:
        response = await client.get("/health")
    finally:
        app.dependency_overrides.pop(health_repo, None)

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "unavailable"}


def test_render_postgres_urls_normalize_to_asyncpg() -> None:
    render = normalize_database_url(
        "postgres://opencollege:secret@dpg-example-a.oregon-postgres.render.com/opencollege"
    )
    assert render.startswith("postgresql+asyncpg://")
    assert "dpg-example-a.oregon-postgres.render.com" in render

    already_async = normalize_database_url(
        "postgresql+asyncpg://opencollege:secret@localhost:5432/opencollege"
    )
    assert already_async.startswith("postgresql+asyncpg://")

    sqlite = normalize_database_url("sqlite+aiosqlite:///./opencollege.db")
    assert sqlite == "sqlite+aiosqlite:///./opencollege.db"
