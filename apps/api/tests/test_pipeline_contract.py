"""The pipeline CLI writes to tables that the API owns on Postgres."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from src import db
from src.main import app
from tests.conftest import TEST_POSTGRES_URL

REPO_ROOT = Path(__file__).resolve().parents[3]

pytestmark = pytest.mark.skipif(not TEST_POSTGRES_URL, reason="needs TEST_POSTGRES_URL")


def _run_pipeline(database_url: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "DATABASE_URL": database_url,
        "PYTHONPATH": str(REPO_ROOT / "services" / "kb-pipeline" / "src"),
    }
    return subprocess.run(
        [sys.executable, "-m", "kb_pipeline", *arguments], cwd=REPO_ROOT, env=env, capture_output=True, text=True
    )


async def _start_api_and_count_institutions(database_url: str) -> int:
    await db.engine.dispose()
    db.configure_engine(database_url)
    try:
        async with app.router.lifespan_context(app):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                return len((await client.get("/api/explorer")).json()["institutions"])
    finally:
        await db.engine.dispose()


async def test_pipeline_leaves_table_creation_to_the_api(database_url: str) -> None:
    result = _run_pipeline(database_url, "ingest", "--connector", "yaml_overrides")
    assert result.returncode == 1
    assert "alembic upgrade head" in result.stderr


async def test_pipeline_publishes_into_a_database_the_api_created(database_url: str) -> None:
    before = await _start_api_and_count_institutions(database_url)
    for arguments in (["ingest", "--connector", "yaml_overrides"], ["resolve", "--release-tag", "nightly"]):
        result = _run_pipeline(database_url, *arguments)
        assert result.returncode == 0, result.stderr
    assert await _start_api_and_count_institutions(database_url) == before > 0
