import json
from datetime import datetime
from typing import Any

from src.modules.data_platform.dtos.platform import (
    DataReleaseDto,
    FieldProvenanceDto,
    InstitutionClaimDto,
    InstitutionProvenanceDto,
    SourceSnapshotDto,
)
from src.modules.data_platform.models.platform import DataRelease, InstitutionClaim, SourceSnapshot
from src.modules.data_platform.responses.platform import (
    DataReleaseResponse,
    FieldProvenanceResponse,
    InstitutionProvenanceResponse,
)


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.replace(microsecond=0).isoformat()


def to_release_dto(entity: DataRelease) -> DataReleaseDto:
    report = json.loads(entity.quality_report_json or "{}")
    return DataReleaseDto(
        release_id=entity.release_id,
        version_tag=entity.version_tag,
        status=entity.status,
        institution_count=entity.institution_count,
        claim_count=entity.claim_count,
        quarantined_count=entity.quarantined_count,
        quality_report=report if isinstance(report, dict) else {},
        content_hash=entity.content_hash,
        published_at=_iso(entity.published_at),
    )


def to_snapshot_dto(entity: SourceSnapshot) -> SourceSnapshotDto:
    return SourceSnapshotDto(
        id=entity.id,
        connector_id=entity.connector_id,
        external_id=entity.external_id,
        source_url=entity.source_url,
        content_sha256=entity.content_sha256,
        http_status=entity.http_status,
        parser_version=entity.parser_version,
        fetched_at=entity.fetched_at,
        raw_payload=entity.raw_payload,
    )


def to_snapshot_entity(dto: SourceSnapshotDto) -> SourceSnapshot:
    return SourceSnapshot(
        id=dto.id,
        connector_id=dto.connector_id,
        external_id=dto.external_id,
        source_url=dto.source_url,
        content_sha256=dto.content_sha256,
        http_status=dto.http_status,
        parser_version=dto.parser_version,
        fetched_at=dto.fetched_at,
        raw_payload=dto.raw_payload,
    )


def to_claim_dto(entity: InstitutionClaim) -> InstitutionClaimDto:
    return InstitutionClaimDto(
        id=entity.id,
        snapshot_id=entity.snapshot_id,
        institution_slug=entity.institution_slug,
        ipeds_unitid=entity.ipeds_unitid,
        cycle_year=entity.cycle_year,
        domain=entity.domain,
        field_key=entity.field_key,
        value_json=entity.value_json,
        source_tier=entity.source_tier,
        source_url=entity.source_url,
        confidence=entity.confidence,
        observed_at=entity.observed_at,
        verified_by=entity.verified_by,
        verified_at=entity.verified_at,
        quarantined=entity.quarantined,
        quarantine_reason=entity.quarantine_reason,
    )


def to_claim_entity(dto: InstitutionClaimDto) -> InstitutionClaim:
    return InstitutionClaim(
        id=dto.id,
        snapshot_id=dto.snapshot_id,
        institution_slug=dto.institution_slug,
        ipeds_unitid=dto.ipeds_unitid,
        cycle_year=dto.cycle_year,
        domain=dto.domain,
        field_key=dto.field_key,
        value_json=dto.value_json,
        source_tier=dto.source_tier,
        source_url=dto.source_url,
        confidence=dto.confidence,
        observed_at=dto.observed_at,
        verified_by=dto.verified_by,
        verified_at=dto.verified_at,
        quarantined=dto.quarantined,
        quarantine_reason=dto.quarantine_reason,
    )


def to_claim_provenance_dto(claim: InstitutionClaimDto) -> FieldProvenanceDto:
    return FieldProvenanceDto(
        field_key=claim.field_key,
        domain=claim.domain,
        value=json.loads(claim.value_json),
        source_tier=claim.source_tier,
        source_url=claim.source_url,
        confidence=claim.confidence,
        observed_at=_iso(claim.observed_at) or "",
        cycle_year=claim.cycle_year,
        quarantined=claim.quarantined,
        quarantine_reason=claim.quarantine_reason,
    )


def to_provenance_dto(
    *,
    slug: str,
    ipeds_unitid: int | None,
    release: DataReleaseDto | None,
    claims: list[InstitutionClaimDto],
) -> InstitutionProvenanceDto:
    return InstitutionProvenanceDto(
        slug=slug,
        ipeds_unitid=ipeds_unitid,
        release_id=None if release is None else release.release_id,
        version_tag=None if release is None else release.version_tag,
        fields=[to_claim_provenance_dto(claim) for claim in claims],
    )


def to_release_response(dto: DataReleaseDto) -> DataReleaseResponse:
    return DataReleaseResponse(
        release_id=dto.release_id,
        version_tag=dto.version_tag,
        status=dto.status,
        institution_count=dto.institution_count,
        claim_count=dto.claim_count,
        quarantined_count=dto.quarantined_count,
        quality_report=dto.quality_report,
        content_hash=dto.content_hash,
        published_at=dto.published_at,
    )


def to_provenance_response(dto: InstitutionProvenanceDto) -> InstitutionProvenanceResponse:
    return InstitutionProvenanceResponse(
        slug=dto.slug,
        ipeds_unitid=dto.ipeds_unitid,
        release_id=dto.release_id,
        version_tag=dto.version_tag,
        fields=[
            FieldProvenanceResponse(
                field_key=item.field_key,
                domain=item.domain,
                value=item.value,
                source_tier=item.source_tier,
                source_url=item.source_url,
                confidence=item.confidence,
                observed_at=item.observed_at,
                cycle_year=item.cycle_year,
                quarantined=item.quarantined,
                quarantine_reason=item.quarantine_reason,
            )
            for item in dto.fields
        ],
    )


def dump_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)
