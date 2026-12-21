from sqlalchemy.ext.asyncio import AsyncSession

from src.data.gold_cache import set_gold_serving_cache
from src.modules.data_platform.dtos.platform import DataReleaseDto, InstitutionProvenanceDto
from src.modules.data_platform.service import DataPlatformService


class DataPlatformOrchestrator:
    def __init__(self, session: AsyncSession, platform: DataPlatformService) -> None:
        self._session = session
        self._platform = platform

    async def get_latest_published_release(self) -> DataReleaseDto:
        return await self._platform.get_latest_published_release()

    async def get_institution_provenance(self, slug: str) -> InstitutionProvenanceDto:
        return await self._platform.get_institution_provenance(slug)

    async def sync_gold_release_from_overrides(self) -> DataReleaseDto | None:
        try:
            release = await self._platform.sync_gold_release_from_overrides()
            serving = await self._platform.serving_snapshot()
            set_gold_serving_cache(serving)
            await self._session.commit()
            return release
        except Exception:
            await self._session.rollback()
            raise