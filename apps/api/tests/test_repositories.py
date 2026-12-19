import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src import db as db_module
from src.repositories.institution import InstitutionRepository
from src.repositories.pathway import PathwayRepository
from src.seed import seed_if_empty


@pytest.mark.asyncio
async def test_seeded_repository_returns_berkeley_and_tag_pathways(client) -> None:
    async with db_module.SessionLocal() as session:
        await seed_if_empty(session)
        institutions = InstitutionRepository(session)
        pathways = PathwayRepository(session)
        berkeley = await institutions.get_by_slug("uc-berkeley")
        assert berkeley is not None
        assert berkeley.tagParticipates is False
        tag_paths = await pathways.list_filtered(tag_only=True)
        assert tag_paths
        assert all(path.tagEligible for path in tag_paths)
        assert all(path.universityId == "uc-davis" for path in tag_paths)
