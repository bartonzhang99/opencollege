import logging
from ipaddress import IPv6Address, ip_address

from fastapi import Request

from src.config import settings
from src.shared.rate_limit import SlidingWindow

logger = logging.getLogger(__name__)
_warnings = SlidingWindow()


def visitor_key(request: Request) -> str:
    """Identify the network that a request comes from, to limit what one visitor can do.

    Behind a proxy, the connection comes from the proxy, so read the header that it sets. Never use
    `X-Forwarded-For` for this: a visitor can write its first address themselves.
    """
    connection = request.client.host if request.client is not None else "unknown"
    header = settings.client_ip_header.strip()
    if header:
        visitor = _network(request.headers.get(header, ""))
        if visitor is not None:
            return visitor
        if _warnings.hit(header, [(3600, 1)]) is None:
            logger.warning("CLIENT_IP_HEADER=%s holds no address, so visitors share one limit", header)
    return _network(connection) or connection


def _network(address: str) -> str | None:
    try:
        parsed = ip_address(address.strip())
    except ValueError:
        return None
    if not isinstance(parsed, IPv6Address):
        return str(parsed)
    if parsed.ipv4_mapped is not None:
        return str(parsed.ipv4_mapped)
    # One home or phone usually gets a whole /64 and can use any address in it.
    return f"{IPv6Address(int(parsed) >> 64 << 64)}/64"
