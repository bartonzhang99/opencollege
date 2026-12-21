from typing import Any

from pydantic import BaseModel


class DataReleaseResponse(BaseModel):
    release_id: str
    version_tag: str
    status: str
    institution_count: int
    claim_count: int
    quarantined_count: int
    quality_report: dict[str, Any]
    content_hash: str | None = None
    published_at: str | None


class FieldProvenanceResponse(BaseModel):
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


class InstitutionProvenanceResponse(BaseModel):
    slug: str
    ipeds_unitid: int | None
    release_id: str | None
    version_tag: str | None
    fields: list[FieldProvenanceResponse]
