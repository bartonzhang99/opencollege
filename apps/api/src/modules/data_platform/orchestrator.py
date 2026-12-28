import logging

from sqlalchemy.ext.asyncio import AsyncSession

from src.data.gold_cache import set_gold_serving_cache
from src.modules.data_platform.dtos.platform import DataReleaseDto, InstitutionProvenanceDto
from src.modules.data_platform.errors import DataPlatformError, DataQualityError
from src.modules.data_platform.service import DataPlatformService

logger = logging.getLogger(__name__)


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
            release = await self._sync_or_keep_last_release()
            serving = await self._platform.serving_snapshot()
            set_gold_serving_cache(serving)
            await self._session.commit()
            return release
        except Exception:
            await self._session.rollback()
            raise

    async def _sync_or_keep_last_release(self) -> DataReleaseDto:
        try:
            return await self._platform.sync_gold_release_from_overrides()
        except DataQualityError as error:
            # Discard the rejected claims, keep a record of the failure, and serve the last good release.
            await self._session.rollback()
            await self._platform.record_blocked_release(error)
            await self._session.commit()
            try:
                release = await self._platform.get_latest_published_release()
            except DataPlatformError:
                raise error from None
            logger.error("%s. Serving release %s instead.", error.detail, release.version_tag)
            return release
