import os
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient

# Set to a Postgres server, such as postgresql://postgres:postgres@localhost:5432/postgres,
# to give every test its own Postgres database instead of a SQLite file.
TEST_POSTGRES_URL = os.environ.get("TEST_POSTGRES_URL")


@pytest.fixture
async def database_url(tmp_path: Path) -> AsyncIterator[str]:
    if not TEST_POSTGRES_URL:
        yield f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"
        return
    name = f"test_{uuid4().hex}"
    admin = await asyncpg.connect(TEST_POSTGRES_URL)
    try:
        await admin.execute(f'CREATE DATABASE "{name}"')
        yield f"{TEST_POSTGRES_URL.rsplit('/', 1)[0]}/{name}"
        await admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')
    finally:
        await admin.close()


@pytest.fixture
async def client(database_url: str) -> AsyncIterator[AsyncClient]:
    from src import db as db_module
    from src.api.deps import counselor_rate_limit_service
    from src.main import app

    counselor_rate_limit_service().reset()
    await db_module.engine.dispose()
    db_module.configure_engine(database_url)

    transport = ASGITransport(app=app)
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=transport, base_url="http://test") as async_client:
            yield async_client

    counselor_rate_limit_service().reset()
    await db_module.engine.dispose()
