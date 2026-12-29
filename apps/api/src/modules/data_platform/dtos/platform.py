from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

ReleaseStatus = Literal["building", "published", "failed"]


@dataclass(frozen=True)
class SourceSnapshotDto:
    id: str
    connector_id: str
    external_id: str
    source_url: str
    content_sha256: str
    http_status: int
    parser_version: str
    fetched_at: datetime
    raw_payload: str


@dataclass(frozen=True)
class InstitutionClaimDto:
    id: str
    snapshot_id: str
    institution_slug: str
    ipeds_unitid: int | None
    cycle_year: str | None
    domain: str
    field_key: str
    value_json: str
    source_tier: str
    source_url: str
    confidence: float
    observed_at: datetime
    verified_by: str | None
    verified_at: str | None
    quarantined: bool
    quarantine_reason: str | None


@dataclass(frozen=True)
class DataReleaseDto:
    release_id: str
    version_tag: str
    status: str
    institution_count: int
    claim_count: int
    quarantined_count: int
    quality_report: dict[str, Any]
    content_hash: str | None
    published_at: str | None


@dataclass(frozen=True)
class FieldProvenanceDto:
    field_key: str
    domain: str
    value: Any
    source_tier: str
    source_url: str
    confidence: float
    observed_at: str
    cycle_year: str | None
    quarantined: bool
    quarantine_reason: str | None


@dataclass(frozen=True)
class CanonicalInstitutionDto:
    release_id: str
    slug: str
    ipeds_unitid: int | None
    payload_json: str


@dataclass(frozen=True)
class InstitutionProvenanceDto:
    slug: str
    ipeds_unitid: int | None
    release_id: str | None
    version_tag: str | None
    fields: list[FieldProvenanceDto]
