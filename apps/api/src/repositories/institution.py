import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.orm import Institution, Major
from src.schemas.api import InstitutionDetail, Major as MajorSchema


class InstitutionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_all(self) -> list[InstitutionDetail]:
        result = await self._session.execute(select(Institution))
        return [InstitutionDetail.model_validate(json.loads(row.payload)) for row in result.scalars()]

    async def get_by_slug(self, slug: str) -> InstitutionDetail | None:
        result = await self._session.execute(select(Institution).where(Institution.slug == slug))
        row = result.scalar_one_or_none()
        if row is None:
            return None
        return InstitutionDetail.model_validate(json.loads(row.payload))

    async def get_by_id(self, institution_id: str) -> InstitutionDetail | None:
        result = await self._session.execute(select(Institution).where(Institution.id == institution_id))
        row = result.scalar_one_or_none()
        if row is None:
            return None
        return InstitutionDetail.model_validate(json.loads(row.payload))

    async def list_majors(self) -> list[MajorSchema]:
        result = await self._session.execute(select(Major))
        return [MajorSchema.model_validate(json.loads(row.payload)) for row in result.scalars()]
