from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


class SourceUnavailableError(RuntimeError):
    """A source that cannot be read at all, for example because it needs a license."""


@dataclass(frozen=True)
class DiscoveredItem:
    connector_id: str
    external_id: str
    source_url: str
    institution_slug: str | None = None


@dataclass(frozen=True)
class FetchedPayload:
    item: DiscoveredItem
    http_status: int
    body: str
    content_sha256: str


@dataclass(frozen=True)
class ExtractedRecord:
    item: DiscoveredItem
    payload: dict[str, Any]


@dataclass(frozen=True)
class Claim:
    institution_slug: str
    ipeds_unitid: int | None
    cycle_year: str | None
    domain: str
    field_key: str
    value: Any
    source_tier: str
    source_url: str
    confidence: float
    quarantined: bool = False
    quarantine_reason: str | None = None


@dataclass
class ConnectorResult:
    snapshots: list[FetchedPayload] = field(default_factory=list)
    claims: list[Claim] = field(default_factory=list)
    skipped: dict[str, str] = field(default_factory=dict)


class SourceConnector(Protocol):
    connector_id: str
    source_tier: str

    def discover(self, school: str | None = None) -> list[DiscoveredItem]:
        ...

    def fetch(self, item: DiscoveredItem) -> FetchedPayload:
        ...

    def extract(self, fetched: FetchedPayload) -> ExtractedRecord:
        ...

    def emit_claims(self, extracted: ExtractedRecord) -> list[Claim]:
        ...
