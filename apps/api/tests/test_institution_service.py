import pytest

from src.repositories.institution import InstitutionRepository
from src.repositories.pathway import PathwayRepository
from src.services.institution import InstitutionService
from src import db as db_module
from src.seed import seed_if_empty


@pytest.mark.asyncio
async def test_explore_tag_only_returns_davis_pathways(client) -> None:
    async with db_module.SessionLocal() as session:
        await seed_if_empty(session)
        service = InstitutionService(InstitutionRepository(session), PathwayRepository(session))
        institutions, pathways = await service.explore(
            track="cc_transfer",
            query=None,
            major=None,
            tag_only=True,
            college_id=None,
            university_id=None,
        )
        assert pathways
        assert all(path.tagEligible for path in pathways)
        assert [item.id for item in institutions] == ["uc-davis"]
