import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.data.loader import load_order
from src.models.orm import Major
from src.modules.data_platform.models.platform import CanonicalInstitution, DataRelease
from src.modules.data_platform.repository import SERVABLE_RELEASE
from src.schemas.api import InstitutionDetail
from src.schemas.api import Major as MajorSchema


class InstitutionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _published_release_id(self) -> str | None:
        result = await self._session.execute(
            select(DataRelease.release_id)
            .where(*SERVABLE_RELEASE)
            .order_by(DataRelease.published_at.desc())
        )
        return result.scalars().first()

    async def list_all(self) -> list[InstitutionDetail]:
        release_id = await self._published_release_id()
        if release_id is None:
            return []
        result = await self._session.execute(
            select(CanonicalInstitution).where(CanonicalInstitution.release_id == release_id)
        )
        details: dict[str, InstitutionDetail] = {}
        for row in result.scalars():
            payload = json.loads(row.payload_json)
            explore = payload.get("explore")
            if explore:
                details[row.slug] = InstitutionDetail.model_validate(explore)
        order = load_order()
        ordered_ids = list(order.get("exploreUniversities") or []) + list(order.get("exploreColleges") or [])
        return [details[item_id] for item_id in ordered_ids if item_id in details]

    async def get_by_slug(self, slug: str) -> InstitutionDetail | None:
        release_id = await self._published_release_id()
        if release_id is None:
            return None
        result = await self._session.execute(
            select(CanonicalInstitution).where(
                CanonicalInstitution.release_id == release_id,
                CanonicalInstitution.slug == slug,
            )
        )
        row = result.scalar_one_or_none()
        if row is None:
            return None
        payload = json.loads(row.payload_json)
        explore = payload.get("explore")
        return InstitutionDetail.model_validate(explore) if explore else None

    async def get_by_id(self, institution_id: str) -> InstitutionDetail | None:
        return await self.get_by_slug(institution_id)

    async def list_majors(self) -> list[MajorSchema]:
        result = await self._session.execute(select(Major))
        return [MajorSchema.model_validate(json.loads(row.payload)) for row in result.scalars()]
