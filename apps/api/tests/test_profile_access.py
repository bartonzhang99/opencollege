"""Every feature keyed by profile_id must follow the same access rule."""

import pytest
from httpx import AsyncClient

PLAN = {
    "pathway": "direct_undergrad",
    "entry_term": "Fall 2028",
    "major_slug": "computer-science",
    "target_school_ids": ["uc-berkeley"],
}
PROGRESS = {
    "cc_id": "de-anza",
    "major_slug": "computer-science",
    "target_school_ids": ["uc-davis"],
    "current_gpa": 3.5,
    "completed_transferable_units": 10,
}


async def _register(client: AsyncClient, email: str, claim: str | None = None) -> dict[str, str]:
    response = await client.post(
        "/api/auth/register",
        json={"email": email, "password": "long-password-1", "claim_profile_id": claim},
    )
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def _claimed_workspace(client: AsyncClient) -> tuple[str, str, dict[str, str]]:
    plan = (await client.post("/api/plan/setup", json=PLAN)).json()
    profile_id = plan["profile_id"]
    saved = await client.put("/api/transfer-tracker/progress", json={**PROGRESS, "profile_id": profile_id})
    assert saved.status_code == 200, saved.text
    owner = await _register(client, "owner@example.com", profile_id)
    return profile_id, plan["tasks"][0]["id"], owner


@pytest.mark.parametrize("signed_in", [False, True])
async def test_claimed_profile_is_closed_to_everyone_else(client: AsyncClient, signed_in: bool) -> None:
    profile_id, task_id, owner = await _claimed_workspace(client)
    other = await _register(client, "other@example.com") if signed_in else {}
    params = {"profile_id": profile_id}

    plan = await client.get("/api/plan", params=params, headers=other)
    assert plan.json()["has_plan"] is False
    transfer = await client.get("/api/transfer-tracker/plan", params=params, headers=other)
    assert transfer.json()["current_gpa"] == 0
    portfolios = await client.get("/api/portfolios", params={**params, "bootstrap": False}, headers=other)
    assert portfolios.json()["has_portfolios"] is False
    edit = await client.patch(
        f"/api/plan/tasks/{task_id}",
        json={"profile_id": profile_id, "status": "done"},
        headers=other,
    )
    assert edit.status_code == 404

    own_plan = (await client.get("/api/plan", params=params, headers=owner)).json()
    assert own_plan["has_plan"] is True
    assert all(task["status"] == "todo" for task in own_plan["tasks"])
    own_transfer = await client.get("/api/transfer-tracker/plan", params=params, headers=owner)
    assert own_transfer.json()["current_gpa"] == 3.5


async def test_guest_keeps_access_to_an_unclaimed_profile(client: AsyncClient) -> None:
    plan = (await client.post("/api/plan/setup", json=PLAN)).json()
    again = await client.get("/api/plan", params={"profile_id": plan["profile_id"]})
    assert again.json()["has_plan"] is True


async def test_guest_cannot_write_to_a_claimed_profile(client: AsyncClient) -> None:
    profile_id, _, owner = await _claimed_workspace(client)
    target = {"profile_id": profile_id}
    replies = [
        await client.post("/api/plan/setup", json={**PLAN, **target, "major_slug": "economics"}),
        await client.put("/api/transfer-tracker/progress", json={**PROGRESS, **target, "current_gpa": 1.0}),
        await client.get("/api/portfolios", params=target),
    ]
    assert [reply.status_code for reply in replies] == [404] * 3
    own = await client.get("/api/transfer-tracker/plan", params=target, headers=owner)
    assert own.json()["current_gpa"] == 3.5


@pytest.mark.parametrize("path", ["/api/portfolios", "/api/plan", "/api/transfer-tracker/plan"])
async def test_overlong_profile_id_is_rejected(client: AsyncClient, path: str) -> None:
    response = await client.get(path, params={"profile_id": "x" * 37})
    assert response.status_code == 422
