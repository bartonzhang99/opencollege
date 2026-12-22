import pytest
from httpx import AsyncClient


def _portfolio(body: dict, name: str) -> dict:
    match = next(item for item in body["portfolios"] if item["name"]["en"] == name)
    return match


def _step(workspace: dict, title: str) -> dict:
    return next(item for item in workspace["steps"] if item["title"]["en"] == title)


@pytest.mark.asyncio
async def test_guest_bootstrap_seeds_grouped_starter_portfolios(client: AsyncClient) -> None:
    response = await client.get("/api/portfolios")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["has_portfolios"] is True
    assert body["profile_id"]
    names = [item["name"]["en"] for item in body["portfolios"]]
    assert names == ["UC CS Transfer", "Private CS Reach", "CSU Bay Area Safety"]
    uc = _portfolio(body, "UC CS Transfer")
    assert {school["id"] for school in uc["schools"]} == {"uc-berkeley", "ucla", "ucsd", "uc-davis"}
    assert uc["name"]["zh-Hans"] == "UC 计算机转学"
    davis = next(school for school in uc["schools"] if school["id"] == "uc-davis")
    assert davis["tag_participates"] is True
    assert davis["highlight"]["en"] == "TAG campus"
    assert davis["status_key"] == "just_starting"
    private = _portfolio(body, "Private CS Reach")
    assert {school["id"] for school in private["schools"]} == {"stanford", "mit", "cmu"}
    safety = _portfolio(body, "CSU Bay Area Safety")
    assert {school["id"] for school in safety["schools"]} == {"sjsu", "cal-poly-slo"}
    assert body["hero"]["stage_key"] == "getting_started"
    assert body["hero"]["stage"]["en"] == "Getting Started"
    assert body["quick_win"] is not None
    assert body["quick_win"]["minutes"] > 0
    assert body["quick_win"]["action"] == "start"
    assert {item["key"] for item in body["milestones"]} == {
        "transfer_foundation",
        "uc_tag",
        "safety_locked",
        "applications_submitted",
    }
    assert all(item["unlocked"] is False for item in body["milestones"])
    again = await client.get("/api/portfolios", params={"profile_id": body["profile_id"]})
    assert again.status_code == 200
    assert [item["id"] for item in again.json()["portfolios"]] == [item["id"] for item in body["portfolios"]]


@pytest.mark.asyncio
async def test_shared_step_moves_every_school_and_school_step_is_local(client: AsyncClient) -> None:
    seeded = await client.get("/api/portfolios")
    assert seeded.status_code == 200, seeded.text
    body = seeded.json()
    profile_id = body["profile_id"]
    uc = _portfolio(body, "UC CS Transfer")
    workspace = await client.get(f"/api/portfolios/{uc['id']}", params={"profile_id": profile_id})
    assert workspace.status_code == 200, workspace.text
    detail = workspace.json()
    stage_keys = [item["key"] for item in detail["stages"]]
    assert stage_keys[:4] == ["academics", "materials", "specifics", "submit"]
    shared = _step(detail, "Reach 60 semester units of transferable credit")
    assert shared["scope"] == "shared"
    assert shared["schools_moved"] == 4
    berkeley = _step(detail, "Check Berkeley CS 61A, 61B, and 61C equivalents")
    assert berkeley["scope"] == "school"
    assert berkeley["school_id"] == "uc-berkeley"
    tag = _step(detail, "Submit TAG for UC Davis")
    assert tag["school_id"] == "uc-davis"

    done = await client.patch(
        f"/api/portfolios/{uc['id']}/steps/{shared['id']}",
        json={"profile_id": profile_id, "status": "done"},
    )
    assert done.status_code == 200, done.text
    mutated = done.json()
    assert mutated["dashboard"]["hero"]["streak_days"] == 1
    assert mutated["dashboard"]["hero"]["stage_key"] == "making_progress"
    updated = mutated["workspace"]
    assert updated is not None
    schools = {item["id"]: item for item in updated["portfolio"]["schools"]}
    assert schools["ucla"]["completed_count"] == 1
    assert schools["uc-berkeley"]["completed_count"] == 1
    assert schools["ucsd"]["completed_count"] == 1
    assert schools["uc-davis"]["completed_count"] == 1
    before_berkeley = schools["uc-berkeley"]["readiness_pct"]
    before_ucla = schools["ucla"]["readiness_pct"]

    started = await client.patch(
        f"/api/portfolios/{uc['id']}/steps/{berkeley['id']}",
        json={"profile_id": profile_id, "status": "in_progress"},
    )
    assert started.status_code == 200, started.text
    finished = await client.patch(
        f"/api/portfolios/{uc['id']}/steps/{berkeley['id']}",
        json={"profile_id": profile_id, "status": "done"},
    )
    assert finished.status_code == 200, finished.text
    after = {item["id"]: item for item in finished.json()["workspace"]["portfolio"]["schools"]}
    assert after["uc-berkeley"]["completed_count"] == schools["uc-berkeley"]["completed_count"] + 1
    assert after["ucla"]["completed_count"] == schools["ucla"]["completed_count"]
    assert after["uc-berkeley"]["readiness_pct"] > before_berkeley
    assert after["ucla"]["readiness_pct"] == before_ucla


@pytest.mark.asyncio
async def test_existing_application_plan_groups_saved_schools(client: AsyncClient) -> None:
    setup = await client.post(
        "/api/plan/setup",
        json={
            "pathway": "ca_cc_transfer",
            "entry_term": "Fall 2028",
            "major_slug": "computer-science",
            "target_school_ids": ["uc-davis", "uc-berkeley", "sjsu"],
            "cc_id": "de-anza",
        },
    )
    assert setup.status_code == 201, setup.text
    profile_id = setup.json()["profile_id"]
    loaded = await client.get("/api/portfolios", params={"profile_id": profile_id})
    assert loaded.status_code == 200, loaded.text
    body = loaded.json()
    names = {item["name"]["en"] for item in body["portfolios"]}
    assert "Private CS Reach" not in names
    assert "UC CS Transfer" in names
    assert "CSU Bay Area Safety" in names
    uc = _portfolio(body, "UC CS Transfer")
    csu = _portfolio(body, "CSU Bay Area Safety")
    assert {school["id"] for school in uc["schools"]} == {"uc-davis", "uc-berkeley"}
    assert {school["id"] for school in csu["schools"]} == {"sjsu"}


@pytest.mark.asyncio
async def test_transfer_units_sync_into_uc_and_csu_portfolios(client: AsyncClient) -> None:
    setup = await client.post(
        "/api/plan/setup",
        json={
            "pathway": "ca_cc_transfer",
            "entry_term": "Fall 2028",
            "major_slug": "computer-science",
            "target_school_ids": ["uc-davis", "sjsu"],
            "cc_id": "de-anza",
        },
    )
    assert setup.status_code == 201, setup.text
    profile_id = setup.json()["profile_id"]
    saved = await client.put(
        "/api/transfer-tracker/progress",
        json={
            "profile_id": profile_id,
            "cc_id": "de-anza",
            "major_slug": "computer-science",
            "target_school_ids": ["uc-davis", "sjsu"],
            "current_gpa": 3.6,
            "completed_transferable_units": 60,
            "course_statuses": {},
            "cal_getc_statuses": {},
        },
    )
    assert saved.status_code == 200, saved.text
    loaded = await client.get("/api/portfolios", params={"profile_id": profile_id})
    assert loaded.status_code == 200, loaded.text
    body = loaded.json()
    assert body["transfer"]["present"] is True
    assert body["transfer"]["transferable_units_completed"] == 60
    for name in ("UC CS Transfer", "CSU Bay Area Safety"):
        card = _portfolio(body, name)
        detail = await client.get(f"/api/portfolios/{card['id']}", params={"profile_id": profile_id})
        assert detail.status_code == 200, detail.text
        step = _step(detail.json(), "Reach 60 semester units of transferable credit")
        assert step["status"] == "done"
        assert detail.json()["portfolio"]["readiness_pct"] > 0


@pytest.mark.asyncio
async def test_add_school_from_explore_joins_matching_portfolio(client: AsyncClient) -> None:
    seeded = await client.get("/api/portfolios")
    assert seeded.status_code == 200, seeded.text
    profile_id = seeded.json()["profile_id"]
    added = await client.post(
        "/api/portfolios/add-school",
        json={"profile_id": profile_id, "school_id": "uc-irvine"},
    )
    assert added.status_code == 200, added.text
    body = added.json()
    assert body["notice"] == "added"
    assert body["notice_name"]["en"] == "UC CS Transfer"
    uc = _portfolio(body["dashboard"], "UC CS Transfer")
    assert "uc-irvine" in {school["id"] for school in uc["schools"]}
    again = await client.post(
        "/api/portfolios/add-school",
        json={"profile_id": profile_id, "school_id": "uc-irvine"},
    )
    assert again.status_code == 200, again.text
    assert again.json()["notice"] == "already_present"


@pytest.mark.asyncio
async def test_custom_step_and_portfolio_create(client: AsyncClient) -> None:
    seeded = await client.get("/api/portfolios")
    profile_id = seeded.json()["profile_id"]
    created = await client.post(
        "/api/portfolios",
        json={
            "profile_id": profile_id,
            "name": "Economics matches",
            "pathway": "direct_undergrad",
            "entry_term": "Fall 2028",
            "major_slug": "economics",
            "school_ids": ["nyu"],
        },
    )
    assert created.status_code == 201, created.text
    dashboard = created.json()["dashboard"]
    custom_portfolio = _portfolio(dashboard, "Economics matches")
    step = await client.post(
        f"/api/portfolios/{custom_portfolio['id']}/steps",
        json={
            "profile_id": profile_id,
            "title": "Ask NYU about CSS",
            "scope": "school",
            "stage": "specifics",
            "school_id": "nyu",
            "minutes": 15,
        },
    )
    assert step.status_code == 201, step.text
    titles = {item["title"]["en"] for item in step.json()["workspace"]["steps"]}
    assert "Ask NYU about CSS" in titles
    assert any(item["title"]["en"].startswith("Draft") for item in step.json()["workspace"]["steps"])
