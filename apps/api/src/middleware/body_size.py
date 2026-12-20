from collections.abc import Awaitable, Callable
from typing import Any

MAX_REQUEST_BODY_BYTES = 256 * 1024

AsgiApp = Callable[
    [dict[str, Any], Callable[[], Awaitable[dict[str, Any]]], Callable[[dict[str, Any]], Awaitable[None]]],
    Awaitable[None],
]


class RequestBodySizeLimitMiddleware:
    """Reject HTTP bodies larger than 256 KiB with 413, including chunked uploads."""

    def __init__(self, app: AsgiApp, max_body_size: int = MAX_REQUEST_BODY_BYTES) -> None:
        self.app = app
        self.max_body_size = max_body_size

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: Callable[[], Awaitable[dict[str, Any]]],
        send: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        content_length = _content_length(scope)
        if content_length is not None and content_length > self.max_body_size:
            await _drain_request(receive)
            await _send_payload_too_large(send)
            return

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                await self.app(scope, _replay_receive(receive, message), send)
                return
            chunk = message.get("body", b"")
            if not isinstance(chunk, (bytes, bytearray)):
                chunk = b""
            body.extend(chunk)
            if len(body) > self.max_body_size:
                if message.get("more_body", False):
                    await _drain_request(receive)
                await _send_payload_too_large(send)
                return
            if not message.get("more_body", False):
                break

        await self.app(scope, _replay_body(receive, bytes(body)), send)


def _content_length(scope: dict[str, Any]) -> int | None:
    for key, value in scope.get("headers", []):
        if key == b"content-length":
            try:
                parsed = int(value.decode("latin-1"))
            except ValueError:
                return None
            return parsed if parsed >= 0 else None
    return None


async def _drain_request(receive: Callable[[], Awaitable[dict[str, Any]]]) -> None:
    while True:
        message = await receive()
        if message["type"] == "http.disconnect":
            return
        if message["type"] == "http.request" and not message.get("more_body", False):
            return


def _replay_body(
    receive: Callable[[], Awaitable[dict[str, Any]]],
    body: bytes,
) -> Callable[[], Awaitable[dict[str, Any]]]:
    sent = False

    async def replay() -> dict[str, Any]:
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}
        return await receive()

    return replay


def _replay_receive(
    receive: Callable[[], Awaitable[dict[str, Any]]],
    first: dict[str, Any],
) -> Callable[[], Awaitable[dict[str, Any]]]:
    sent = False

    async def replay() -> dict[str, Any]:
        nonlocal sent
        if not sent:
            sent = True
            return first
        return await receive()

    return replay


async def _send_payload_too_large(send: Callable[[dict[str, Any]], Awaitable[None]]) -> None:
    body = b'{"detail":"Payload Too Large"}'
    await send(
        {
            "type": "http.response.start",
            "status": 413,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode("ascii")),
            ],
        }
    )
    await send({"type": "http.response.body", "body": body})
