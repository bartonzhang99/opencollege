import pytest


@pytest.mark.asyncio
async def test_latest_release_is_seeded_from_overrides(client) -> None:
    response = await client.get("/api/v1/data-platform/releases/latest")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "published"
    assert payload["institution_count"] >= 16
    assert payload["claim_count"] >= 1
    assert payload["version_tag"] == "seed-overrides"


@pytest.mark.asyncio
async def test_institution_provenance_includes_human_override_citations(client) -> None:
    response = await client.get("/api/v1/data-platform/institutions/uc-berkeley/provenance")
    assert response.status_code == 200
    payload = response.json()
    assert payload["slug"] == "uc-berkeley"
    assert payload["ipeds_unitid"] == 110635
    assert payload["fields"]
    assert all(item["source_tier"] == "human_override" for item in payload["fields"])
    assert any(item["field_key"] == "deadlines" for item in payload["fields"])
    assert any(item["source_url"].startswith("https://") for item in payload["fields"])


@pytest.mark.asyncio
async def test_unknown_institution_provenance_returns_404(client) -> None:
    response = await client.get("/api/v1/data-platform/institutions/not-a-school/provenance")
    assert response.status_code == 404
