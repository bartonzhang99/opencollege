from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.data_platform.dtos.platform import DataReleaseDto, InstitutionClaimDto, SourceSnapshotDto
from src.modules.data_platform.mappers.platform import (
    to_claim_dto,
    to_claim_entity,
    to_release_dto,
    to_snapshot_dto,
    to_snapshot_entity,
)
from src.modules.data_platform.models.platform import (
    CanonicalAdmissionsCycle,
    CanonicalDeadline,
    CanonicalEssayPrompt,
    CanonicalInstitution,
    CanonicalTransferAgreement,
    DataRelease,
    InstitutionClaim,
    SourceSnapshot,
)


class DataPlatformRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_snapshot(
        self,
        connector_id: str,
        external_id: str,
        content_sha256: str,
    ) -> SourceSnapshotDto | None:
        result = await self._session.execute(
            select(SourceSnapshot).where(
                SourceSnapshot.connector_id == connector_id,
                SourceSnapshot.external_id == external_id,
                SourceSnapshot.content_sha256 == content_sha256,
            )
        )
        entity = result.scalar_one_or_none()
        return to_snapshot_dto(entity) if entity is not None else None

    async def insert_snapshot(self, snapshot: SourceSnapshotDto) -> SourceSnapshotDto:
        entity = to_snapshot_entity(snapshot)
        self._session.add(entity)
        await self._session.flush()
        return to_snapshot_dto(entity)

    async def insert_claim(self, claim: InstitutionClaimDto) -> InstitutionClaimDto:
        entity = to_claim_entity(claim)
        self._session.add(entity)
        await self._session.flush()
        return to_claim_dto(entity)

    async def list_claims(self) -> list[InstitutionClaimDto]:
        result = await self._session.execute(select(InstitutionClaim))
        return [to_claim_dto(entity) for entity in result.scalars().all()]

    async def list_claims_by_slug(self, slug: str) -> list[InstitutionClaimDto]:
        result = await self._session.execute(
            select(InstitutionClaim)
            .where(InstitutionClaim.institution_slug == slug)
            .order_by(InstitutionClaim.domain, InstitutionClaim.field_key, InstitutionClaim.observed_at)
        )
        return [to_claim_dto(entity) for entity in result.scalars().all()]

    async def find_published_release(self) -> DataReleaseDto | None:
        result = await self._session.execute(
            select(DataRelease)
            .where(DataRelease.status == "published")
            .order_by(DataRelease.published_at.desc())
        )
        entity = result.scalars().first()
        return to_release_dto(entity) if entity is not None else None

    async def insert_release(
        self,
        *,
        release_id: str,
        version_tag: str,
        status: str,
        institution_count: int,
        claim_count: int,
        quarantined_count: int,
        quality_report_json: str,
    ) -> DataReleaseDto:
        entity = DataRelease(
            release_id=release_id,
            version_tag=version_tag,
            status=status,
            institution_count=institution_count,
            claim_count=claim_count,
            quarantined_count=quarantined_count,
            quality_report_json=quality_report_json,
            published_at=None,
        )
        self._session.add(entity)
        await self._session.flush()
        return to_release_dto(entity)

    async def publish_release(
        self,
        release_id: str,
        *,
        institution_count: int,
        quality_report_json: str,
        published_at,
    ) -> DataReleaseDto:
        result = await self._session.execute(select(DataRelease).where(DataRelease.release_id == release_id))
        entity = result.scalar_one()
        entity.status = "published"
        entity.institution_count = institution_count
        entity.quality_report_json = quality_report_json
        entity.published_at = published_at
        await self._session.flush()
        return to_release_dto(entity)

    async def insert_canonical_institution(
        self,
        *,
        row_id: str,
        release_id: str,
        slug: str,
        ipeds_unitid: int | None,
        payload_json: str,
    ) -> None:
        self._session.add(
            CanonicalInstitution(
                id=row_id,
                release_id=release_id,
                slug=slug,
                ipeds_unitid=ipeds_unitid,
                payload_json=payload_json,
            )
        )

    async def insert_canonical_cycle(
        self,
        *,
        row_id: str,
        release_id: str,
        institution_slug: str,
        cycle: str,
        payload_json: str,
    ) -> None:
        self._session.add(
            CanonicalAdmissionsCycle(
                id=row_id,
                release_id=release_id,
                institution_slug=institution_slug,
                cycle=cycle,
                payload_json=payload_json,
            )
        )

    async def insert_canonical_deadline(
        self,
        *,
        row_id: str,
        release_id: str,
        institution_slug: str,
        cycle: str,
        plan: str,
        deadline_date: str,
        source_url: str,
        payload_json: str,
    ) -> None:
        self._session.add(
            CanonicalDeadline(
                id=row_id,
                release_id=release_id,
                institution_slug=institution_slug,
                cycle=cycle,
                plan=plan,
                deadline_date=deadline_date,
                source_url=source_url,
                payload_json=payload_json,
            )
        )

    async def insert_canonical_transfer(
        self,
        *,
        row_id: str,
        release_id: str,
        institution_slug: str,
        payload_json: str,
    ) -> None:
        self._session.add(
            CanonicalTransferAgreement(
                id=row_id,
                release_id=release_id,
                institution_slug=institution_slug,
                payload_json=payload_json,
            )
        )

    async def insert_canonical_essay(
        self,
        *,
        row_id: str,
        release_id: str,
        institution_slug: str,
        cycle: str,
        payload_json: str,
    ) -> None:
        self._session.add(
            CanonicalEssayPrompt(
                id=row_id,
                release_id=release_id,
                institution_slug=institution_slug,
                cycle=cycle,
                payload_json=payload_json,
            )
        )
