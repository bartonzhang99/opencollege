from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def client(tmp_path: Path) -> AsyncIterator[AsyncClient]:
    database_url = f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"

    from src.api.deps import counselor_rate_limit_service
    from src.db import Base, configure_engine, engine
    from src.main import app

    counselor_rate_limit_service().reset()
    await engine.dispose()
    configure_engine(database_url)

    from src import db as db_module

    async with db_module.engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=transport, base_url="http://test") as async_client:
            yield async_client

    counselor_rate_limit_service().reset()
    await db_module.engine.dispose()
