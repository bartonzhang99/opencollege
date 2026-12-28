from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.ids import new_uuid
from src.modules.data_platform.dtos.platform import (
    CanonicalInstitutionDto,
    DataReleaseDto,
    InstitutionClaimDto,
    SourceSnapshotDto,
)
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
from src.shared.sql import upsert

# The pipeline CLI also publishes releases into these tables, but without the serving payload
# or a content hash. Only releases built by the API can be served.
SERVABLE_RELEASE = (DataRelease.status == "published", DataRelease.content_hash.is_not(None))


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

    async def find_claim(
        self,
        snapshot_id: str,
        institution_slug: str,
        domain: str,
        field_key: str,
    ) -> InstitutionClaimDto | None:
        result = await self._session.execute(
            select(InstitutionClaim).where(
                InstitutionClaim.snapshot_id == snapshot_id,
                InstitutionClaim.institution_slug == institution_slug,
                InstitutionClaim.domain == domain,
                InstitutionClaim.field_key == field_key,
            )
        )
        entity = result.scalar_one_or_none()
        return to_claim_dto(entity) if entity is not None else None

    async def insert_claim(self, claim: InstitutionClaimDto) -> InstitutionClaimDto:
        existing = await self.find_claim(claim.snapshot_id, claim.institution_slug, claim.domain, claim.field_key)
        if existing is not None:
            return existing
        entity = to_claim_entity(claim)
        self._session.add(entity)
        await self._session.flush()
        return to_claim_dto(entity)

    async def list_claims(
        self,
        *,
        institution_slug: str | None = None,
        domain: str | None = None,
        field_key: str | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> list[InstitutionClaimDto]:
        query = select(InstitutionClaim)
        if institution_slug:
            query = query.where(InstitutionClaim.institution_slug == institution_slug)
        if domain:
            query = query.where(InstitutionClaim.domain == domain)
        if field_key:
            query = query.where(InstitutionClaim.field_key == field_key)
        query = query.order_by(InstitutionClaim.institution_slug, InstitutionClaim.domain, InstitutionClaim.field_key)
        query = query.offset(offset).limit(limit)
        result = await self._session.execute(query)
        return [to_claim_dto(entity) for entity in result.scalars().all()]

    async def list_all_claims_for_resolve(self) -> list[InstitutionClaimDto]:
        claims: list[InstitutionClaimDto] = []
        offset = 0
        while True:
            batch = await self.list_claims(limit=500, offset=offset)
            claims.extend(batch)
            if len(batch) < 500:
                return claims
            offset += 500

    async def list_claims_by_slug(self, slug: str) -> list[InstitutionClaimDto]:
        result = await self._session.execute(
            select(InstitutionClaim)
            .where(InstitutionClaim.institution_slug == slug)
            .order_by(InstitutionClaim.domain, InstitutionClaim.field_key, InstitutionClaim.observed_at)
        )
        return [to_claim_dto(entity) for entity in result.scalars().all()]

    async def find_published_release(self) -> DataReleaseDto | None:
        result = await self._session.execute(
            select(DataRelease).where(*SERVABLE_RELEASE).order_by(DataRelease.published_at.desc())
        )
        entity = result.scalars().first()
        return to_release_dto(entity) if entity is not None else None

    async def find_published_release_by_hash(self, content_hash: str) -> DataReleaseDto | None:
        result = await self._session.execute(
            select(DataRelease).where(
                DataRelease.status == "published",
                DataRelease.content_hash == content_hash,
            )
        )
        entity = result.scalars().first()
        return to_release_dto(entity) if entity is not None else None

    async def list_canonical_institutions(self, release_id: str) -> list[CanonicalInstitutionDto]:
        result = await self._session.execute(
            select(CanonicalInstitution).where(CanonicalInstitution.release_id == release_id)
        )
        return [
            CanonicalInstitutionDto(
                release_id=entity.release_id,
                slug=entity.slug,
                ipeds_unitid=entity.ipeds_unitid,
                payload_json=entity.payload_json,
            )
            for entity in result.scalars().all()
        ]

    async def find_canonical_institution_payload(self, slug: str) -> CanonicalInstitutionDto | None:
        release = await self.find_published_release()
        if release is None:
            return None
        result = await self._session.execute(
            select(CanonicalInstitution).where(
                CanonicalInstitution.release_id == release.release_id,
                CanonicalInstitution.slug == slug,
            )
        )
        entity = result.scalar_one_or_none()
        if entity is None:
            return None
        return CanonicalInstitutionDto(
            release_id=entity.release_id,
            slug=entity.slug,
            ipeds_unitid=entity.ipeds_unitid,
            payload_json=entity.payload_json,
        )

    async def insert_failed_release_if_absent(
        self,
        *,
        version_tag: str,
        claim_count: int,
        quality_report_json: str,
        content_hash: str,
    ) -> None:
        await self._session.execute(
            upsert(self._session, DataRelease)
            .values(
                release_id=new_uuid(),
                version_tag=version_tag,
                status="failed",
                institution_count=0,
                claim_count=claim_count,
                quarantined_count=0,
                quality_report_json=quality_report_json,
                content_hash=content_hash,
            )
            .on_conflict_do_nothing(index_elements=[DataRelease.version_tag])
        )

    async def update_published_at(self, release_id: str, published_at: datetime) -> DataReleaseDto:
        result = await self._session.execute(select(DataRelease).where(DataRelease.release_id == release_id))
        entity = result.scalar_one()
        entity.published_at = published_at
        await self._session.flush()
        return to_release_dto(entity)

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
        content_hash: str | None = None,
    ) -> DataReleaseDto:
        entity = DataRelease(
            release_id=release_id,
            version_tag=version_tag,
            status=status,
            institution_count=institution_count,
            claim_count=claim_count,
            quarantined_count=quarantined_count,
            quality_report_json=quality_report_json,
            content_hash=content_hash,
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
