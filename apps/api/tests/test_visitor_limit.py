import pytest
from fastapi import Request

from src.api.visitor import visitor_key
from src.config import settings
from src.shared import rate_limit
from src.shared.rate_limit import SlidingWindow


def request_from(connection: str, **headers: str) -> Request:
    raw = [(name.replace("_", "-").encode(), value.encode()) for name, value in headers.items()]
    return Request({"type": "http", "headers": raw, "client": (connection, 1)})


@pytest.mark.parametrize(
    ("header", "address", "expected"),
    [
        ("CF-Connecting-IP", "203.0.113.9", "203.0.113.9"),
        ("CF-Connecting-IP", "2001:db8:1:2:3:4:5:6", "2001:db8:1:2::/64"),
        ("CF-Connecting-IP", "::ffff:203.0.113.9", "203.0.113.9"),
        ("CF-Connecting-IP", "not an address", "10.0.0.1"),
        ("", "203.0.113.9", "10.0.0.1"),
    ],
)
def test_visitor_key(monkeypatch: pytest.MonkeyPatch, header: str, address: str, expected: str) -> None:
    monkeypatch.setattr(settings, "client_ip_header", header)
    request = request_from("10.0.0.1", cf_connecting_ip=address, x_forwarded_for="198.51.100.1")
    assert visitor_key(request) == expected


def test_sliding_window(monkeypatch: pytest.MonkeyPatch) -> None:
    now = 1000.0
    monkeypatch.setattr(rate_limit.time, "monotonic", lambda: now)
    window = SlidingWindow()
    limits = [(60, 2), (600, 3)]
    assert [window.hit("a", limits) for _ in range(3)] == [None, None, 60]
    assert window.hit("b", limits) is None
    now += 60
    assert window.hit("a", limits) is None
    now += 60
    assert window.hit("a", limits) == 480
    assert window.hit("a", [(0, 2), (60, 0)]) is None
    now += 700
    window.hit("c", limits)
    assert set(window._hits) == {"c"}
