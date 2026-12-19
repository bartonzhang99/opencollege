from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.orm import KbSource, PipelineRun
from src.schemas.api import KbSourceStatus


class KnowledgeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_sources(self) -> list[KbSourceStatus]:
        result = await self._session.execute(select(KbSource).order_by(KbSource.name))
        sources: list[KbSourceStatus] = []
        for row in result.scalars():
            sources.append(
                KbSourceStatus(
                    id=row.id,
                    name=row.name,
                    url=row.url,
                    cycleYear=row.cycle_year,
                    lastFetchedAt=row.last_fetched_at,
                    contentHash=row.content_hash,
                    diffStatus=row.diff_status,  # type: ignore[arg-type]
                    confidence=row.confidence,
                    publishState=row.publish_state,  # type: ignore[arg-type]
                )
            )
        return sources

    async def last_run_at(self) -> str | None:
        result = await self._session.execute(
            select(PipelineRun).order_by(PipelineRun.started_at.desc())
        )
        row = result.scalars().first()
        if row is None:
            return None
        return row.finished_at or row.started_at
