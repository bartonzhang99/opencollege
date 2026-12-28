"""What the API serves after school data edits, reverts, and failed quality gates."""

import asyncio
import shutil
from collections.abc import AsyncIterator, Callable
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text

from src import db
from src.data.gold_cache import set_gold_serving_cache
from src.data.loader import clear_loader_cache
from src.data.root import clear_data_root_cache, resolve_data_root
from src.main import app
from src.modules.data_platform.errors import DataQualityError
from src.modules.data_platform.models import DataRelease
from src.modules.data_platform.repository import DataPlatformRepository
from src.modules.data_platform.service import DataPlatformService


@pytest.fixture
async def edit_city(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Callable[[str], None]]:
    data = tmp_path / "data"
    shutil.copytree(resolve_data_root(), data)
    profile = data / "overrides" / "universities" / "stanford" / "profile.yaml"
    original = profile.read_text(encoding="utf-8")
    assert "\ncity: Stanford\n" in original
    monkeypatch.setenv("OPENCOLLEGE_DATA_DIR", str(data))
    clear_data_root_cache()
    await db.engine.dispose()
    db.configure_engine(f"sqlite+aiosqlite:///{tmp_path / 'release.db'}")

    def edit(city: str) -> None:
        profile.write_text(original.replace("\ncity: Stanford\n", f"\ncity: {city}\n"), encoding="utf-8")

    yield edit

    await db.engine.dispose()
    set_gold_serving_cache(None)
    monkeypatch.undo()
    clear_data_root_cache()
    clear_loader_cache()


async def _served_city_after_restart() -> str:
    clear_loader_cache()
    async with app.router.lifespan_context(app):
        return await _served_city()


async def _served_city() -> str:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        institutions = (await client.get("/api/explorer")).json()["institutions"]
    return next(item["city"] for item in institutions if item["slug"] == "stanford")


async def test_reverting_an_edit_serves_the_earlier_release_again(edit_city: Callable[[str], None]) -> None:
    assert await _served_city_after_restart() == "Stanford"
    edit_city("Wrong City")
    assert await _served_city_after_restart() == "Wrong City"
    edit_city("Stanford")
    assert await _served_city_after_restart() == "Stanford"
    assert await _served_city_after_restart() == "Stanford"


async def test_reverting_an_edit_together_with_another_change(edit_city: Callable[[str], None]) -> None:
    assert await _served_city_after_restart() == "Stanford"
    edit_city("Wrong City")
    assert await _served_city_after_restart() == "Wrong City"
    edit_city("Stanford")
    other_file = resolve_data_root() / "overrides" / "universities" / "mit" / "profile.yaml"
    other_file.write_text(other_file.read_text(encoding="utf-8") + "\n# reviewed\n", encoding="utf-8")
    assert await _served_city_after_restart() == "Stanford"


async def test_failed_quality_gate_keeps_the_last_release_and_is_recorded(
    edit_city: Callable[[str], None],
) -> None:
    assert await _served_city_after_restart() == "Stanford"
    edit_city('""')
    assert await _served_city_after_restart() == "Stanford"
    assert await _served_city_after_restart() == "Stanford"
    async with db.SessionLocal() as session:
        failed = (await session.scalars(select(DataRelease).where(DataRelease.status == "failed"))).all()
    assert len(failed) == 1
    assert "stanford.city is null" in failed[0].quality_report_json
    edit_city("Palo Alto")
    assert await _served_city_after_restart() == "Palo Alto"


async def test_failed_quality_gate_stops_startup_when_nothing_can_be_served(
    edit_city: Callable[[str], None],
) -> None:
    edit_city('""')
    with pytest.raises(DataQualityError, match="stanford.city is null"):
        await _served_city_after_restart()


async def test_pipeline_release_does_not_replace_the_served_release(edit_city: Callable[[str], None]) -> None:
    assert await _served_city_after_restart() == "Stanford"
    async with db.SessionLocal() as session:
        await session.execute(
            text(
                "INSERT INTO data_releases (release_id, version_tag, status, institution_count, claim_count, "
                "quarantined_count, quality_report_json, published_at) "
                "VALUES ('pipeline', 'nightly', 'published', 1, 1, 0, '{}', '2999-01-01 00:00:00.000000')"
            )
        )
        await session.execute(
            text(
                "INSERT INTO canonical_institutions (id, release_id, slug, payload_json) "
                "VALUES ('row', 'pipeline', 'stanford', '{\"profile.city\": \"Stanford\"}')"
            )
        )
        await session.commit()
    assert await _served_city() == "Stanford"
    assert await _served_city_after_restart() == "Stanford"


async def test_two_workers_can_record_the_same_blocked_release(edit_city: Callable[[str], None]) -> None:
    assert await _served_city_after_restart() == "Stanford"
    error = DataQualityError(version_tag="overrides-x", content_hash="x", claim_count=1, flags=["bad"])

    async def record() -> None:
        async with db.SessionLocal() as session:
            await DataPlatformService(DataPlatformRepository(session)).record_blocked_release(error)
            await session.commit()

    await asyncio.gather(record(), record())
    async with db.SessionLocal() as session:
        failed = (await session.scalars(select(DataRelease).where(DataRelease.status == "failed"))).all()
    assert [release.version_tag for release in failed] == ["overrides-x-blocked"]
