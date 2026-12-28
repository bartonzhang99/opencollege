"""The API and the pipeline CLI share tables on Postgres, so each must work on the other's database."""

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


def _publish_from_pipeline(database_url: str) -> None:
    env = {
        **os.environ,
        "DATABASE_URL": database_url,
        "PYTHONPATH": str(REPO_ROOT / "services" / "kb-pipeline" / "src"),
    }
    for arguments in (["ingest", "--connector", "yaml_overrides"], ["resolve", "--release-tag", "nightly"]):
        result = subprocess.run(
            [sys.executable, "-m", "kb_pipeline", *arguments],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr


async def _start_api_and_count_institutions(database_url: str) -> int:
    await db.engine.dispose()
    db.configure_engine(database_url)
    try:
        async with app.router.lifespan_context(app):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                return len((await client.get("/api/explorer")).json()["institutions"])
    finally:
        await db.engine.dispose()


async def test_api_starts_on_a_database_the_pipeline_created(database_url: str) -> None:
    _publish_from_pipeline(database_url)
    assert await _start_api_and_count_institutions(database_url) > 0


async def test_pipeline_publishes_into_a_database_the_api_created(database_url: str) -> None:
    before = await _start_api_and_count_institutions(database_url)
    _publish_from_pipeline(database_url)
    assert await _start_api_and_count_institutions(database_url) == before > 0
