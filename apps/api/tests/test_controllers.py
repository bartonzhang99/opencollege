import pytest


@pytest.mark.asyncio
async def test_health(client) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_health_cors_allows_configured_origin(client) -> None:
    response = await client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"

    preflight = await client.options(
        "/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == "http://localhost:3000"


@pytest.mark.asyncio
async def test_explorer_filters_transfer_pathways(client) -> None:
    response = await client.get("/api/explorer", params={"track": "cc_transfer", "major": "computer-science"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["pathways"]
    assert all(path["majorId"] == "computer-science" for path in payload["pathways"])
    assert any(item["id"] == "de-anza" for item in payload["institutions"])


@pytest.mark.asyncio
async def test_institution_detail_includes_citations(client) -> None:
    response = await client.get("/api/institutions/stanford")
    assert response.status_code == 200
    payload = response.json()
    assert payload["name"]["zh-Hans"]
    assert payload["deadlines"]
    assert payload["citations"][0]["sourceUrl"].startswith("https://")


@pytest.mark.asyncio
async def test_roadmap_and_counselor_and_pricing_and_kb(client) -> None:
    roadmap = await client.post(
        "/api/roadmap",
        json={
            "track": "cc_transfer",
            "collegeId": "de-anza",
            "gpa": 3.7,
            "majorGpa": 3.8,
            "completedUnits": 48,
            "completedCourseCodes": ["MATH 1A", "CIS 22A"],
            "intendedMajor": "computer-science",
            "targetSchoolIds": ["uc-berkeley", "uc-davis"],
        },
    )
    assert roadmap.status_code == 200
    body = roadmap.json()
    assert body["track"] == "cc_transfer"
    assert body["findings"]
    assert body["semesters"]

    counselor = await client.post(
        "/api/counselor/chat",
        json={"message": "What is on the F-1 visa checklist?", "locale": "en"},
    )
    assert counselor.status_code == 200
    assert "I-20" in counselor.json()["answer"]

    pricing = await client.get("/api/pricing")
    assert pricing.status_code == 200
    assert len(pricing.json()["plans"]) == 3

    kb = await client.get("/api/kb/status")
    assert kb.status_code == 200
    assert kb.json()["sources"]
