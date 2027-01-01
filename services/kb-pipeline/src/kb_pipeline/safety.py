import ipaddress
import socket
from pathlib import Path
from urllib.parse import urlparse

ALLOWED_SCHEMES = {"http", "https"}
BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
}
MAX_REDIRECTS = 5
ASSIST_ACCESS_NOTE = (
    "ASSIST does not allow automated access without permission (https://assist.org/terms-of-use), "
    "and its API needs a licensed key"
)


class UnsafeUrlError(ValueError):
    """Raised when a fetch target is not a safe public HTTP(S) URL."""


class PathTraversalError(ValueError):
    """Raised when a path would escape the knowledge-base root."""


def resolve_under_root(root: Path, candidate: Path | str) -> Path:
    resolved_root = root.resolve()
    raw = Path(candidate)
    resolved = raw.resolve() if raw.is_absolute() else (resolved_root / raw).resolve()
    if not resolved.is_relative_to(resolved_root):
        raise PathTraversalError(f"path escapes knowledge-base root: {candidate}")
    return resolved


def safe_source_filename(source_id: str) -> str:
    if not source_id or source_id in {".", ".."}:
        raise PathTraversalError(f"unsafe source id: {source_id!r}")
    if any(part in source_id for part in ("/", "\\", "..")):
        raise PathTraversalError(f"unsafe source id: {source_id!r}")
    if Path(source_id).is_absolute():
        raise PathTraversalError(f"unsafe source id: {source_id!r}")
    return f"{source_id}.html"


def assert_safe_fetch_url(url: str) -> None:
    parsed = urlparse(url)
    scheme = (parsed.scheme or "").lower()
    if scheme not in ALLOWED_SCHEMES:
        raise UnsafeUrlError(f"disallowed URL scheme: {scheme or 'missing'}")
    hostname = parsed.hostname
    if not hostname:
        raise UnsafeUrlError("URL is missing a hostname")
    if hostname.lower().rstrip(".") in BLOCKED_HOSTNAMES:
        raise UnsafeUrlError(f"blocked hostname: {hostname}")
    if is_assist_host(hostname):
        raise UnsafeUrlError(ASSIST_ACCESS_NOTE)
    _assert_public_host(hostname)


def is_assist_host(hostname: str) -> bool:
    host = hostname.lower().rstrip(".")
    return host == "assist.org" or host.endswith(".assist.org")


def _assert_public_host(hostname: str) -> None:
    try:
        literal = ipaddress.ip_address(hostname)
    except ValueError:
        literal = None
    if literal is not None:
        _assert_public_ip(literal)
        return

    try:
        results = socket.getaddrinfo(hostname, None)
    except socket.gaierror as error:
        raise UnsafeUrlError(f"could not resolve hostname: {hostname}") from error
    if not results:
        raise UnsafeUrlError(f"could not resolve hostname: {hostname}")
    for result in results:
        address = result[4][0]
        _assert_public_ip(ipaddress.ip_address(address))


def _assert_public_ip(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    if (
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
        or address in ipaddress.ip_network("169.254.169.254/32")
        or address in ipaddress.ip_network("fd00:ec2::254/128")
    ):
        raise UnsafeUrlError(f"blocked address: {address}")
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        _assert_public_ip(address.ipv4_mapped)
