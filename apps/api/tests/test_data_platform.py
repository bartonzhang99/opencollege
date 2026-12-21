import pytest

from src.data.gold_cache import set_gold_serving_cache
from src.modules.application_plan.data.plan_catalog import list_schools
from src.modules.transfer_tracker.data.articulation_catalog import list_colleges


@pytest.mark.asyncio
async def test_latest_release_is_seeded_from_overrides(client) -> None:
    response = await client.get("/api/v1/data-platform/releases/latest")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "published"
    assert payload["institution_count"] >= 16
    assert payload["claim_count"] >= 1
    assert payload["content_hash"]
    assert payload["version_tag"].startswith("overrides-")


@pytest.mark.asyncio
async def test_institution_provenance_cites_override_paths(client) -> None:
    response = await client.get("/api/v1/data-platform/institutions/uc-berkeley/provenance")
    assert response.status_code == 200
    payload = response.json()
    assert payload["slug"] == "uc-berkeley"
    assert payload["ipeds_unitid"] == 110635
    assert payload["fields"]
    assert all(item["source_tier"] == "human_override" for item in payload["fields"])
    assert any(item["field_key"] == "deadlines" for item in payload["fields"])
    profile_fields = [item for item in payload["fields"] if item["domain"] == "profile"]
    assert profile_fields
    assert all("overrides/" in item["source_url"] or item["source_url"].startswith("overrides/") for item in profile_fields)
    assert all("admissions.berkeley.edu" not in item["source_url"] for item in profile_fields)


@pytest.mark.asyncio
async def test_gold_sync_is_idempotent_for_unchanged_overrides(client) -> None:
    first = await client.get("/api/v1/data-platform/releases/latest")
    second = await client.get("/api/v1/data-platform/releases/latest")
    assert first.json()["release_id"] == second.json()["release_id"]
    assert first.json()["content_hash"] == second.json()["content_hash"]


@pytest.mark.asyncio
async def test_unknown_institution_provenance_returns_404(client) -> None:
    response = await client.get("/api/v1/data-platform/institutions/not-a-school/provenance")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_product_routes_read_published_gold(client) -> None:
    explorer = await client.get("/api/explorer?track=undergrad")
    assert explorer.status_code == 200
    berkeley = next(item for item in explorer.json()["institutions"] if item["id"] == "uc-berkeley")
    assert berkeley["id"] == "uc-berkeley"

    options = await client.get("/api/transfer-tracker/options")
    assert options.status_code == 200
    assert options.json()["community_colleges"]

    plan = await client.get("/api/plan")
    assert plan.status_code == 200
    assert plan.json()["options"]["schools"]

    set_gold_serving_cache(
        {
            "plan_schools": [
                {
                    "id": "gold-only-school",
                    "name": {"en": "Gold Only", "zh_Hans": "金层学校"},
                    "kind": "private",
                    "tag_participates": False,
                    "pathways": ["direct_undergrad"],
                    "citation": {
                        "sourceName": "Test",
                        "sourceUrl": "https://example.edu/",
                        "cycleYear": "Fall 2028",
                        "lastVerified": "2026-12-15",
                        "snippet": "Gold serving fixture for plan options.",
                    },
                    "early_plan": None,
                    "early_month": None,
                    "early_day": None,
                    "regular_month": 1,
                    "regular_day": 1,
                    "uses_common_app": True,
                    "uses_uc_app": False,
                }
            ],
            "plan_colleges": [],
            "transfer_colleges": [
                {
                    "id": "gold-cc",
                    "name": {"en": "Gold CC", "zh_Hans": "金层社区大学"},
                    "city": "Test",
                    "unit_system": "semester",
                    "citation": {
                        "sourceName": "Test",
                        "sourceUrl": "https://example.edu/",
                        "cycleYear": "Fall 2028",
                        "lastVerified": "2026-12-15",
                        "snippet": "Gold serving fixture for transfer options.",
                    },
                }
            ],
        }
    )
    assert list_schools()[0]["id"] == "gold-only-school"
    assert list_colleges()[0]["id"] == "gold-cc"
    set_gold_serving_cache(None)
