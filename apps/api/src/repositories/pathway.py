import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.orm import Pathway
from src.schemas.api import TransferPathway


class PathwayRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_all(self) -> list[TransferPathway]:
        result = await self._session.execute(select(Pathway))
        return [TransferPathway.model_validate(json.loads(row.payload)) for row in result.scalars()]

    async def list_filtered(
        self,
        *,
        college_id: str | None = None,
        university_id: str | None = None,
        major_id: str | None = None,
        tag_only: bool = False,
    ) -> list[TransferPathway]:
        stmt = select(Pathway)
        if college_id:
            stmt = stmt.where(Pathway.college_id == college_id)
        if university_id:
            stmt = stmt.where(Pathway.university_id == university_id)
        if major_id:
            stmt = stmt.where(Pathway.major_id == major_id)
        if tag_only:
            stmt = stmt.where(Pathway.tag_eligible.is_(True))
        result = await self._session.execute(stmt)
        return [TransferPathway.model_validate(json.loads(row.payload)) for row in result.scalars()]
