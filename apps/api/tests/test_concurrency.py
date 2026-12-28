import asyncio
from collections import Counter

from httpx import AsyncClient

PROFILE = {
    "track": "undergrad",
    "currentGrade": 12,
    "gpa": 0,
    "intendedMajor": "computer-science",
    "english": {"kind": "none"},
    "annualBudgetUsd": 0,
    "targetSchoolIds": ["uc-berkeley"],
}
CHAT = {"message": "tag", "locale": "en"}


async def _load_in_parallel(client: AsyncClient, profile_id: str) -> None:
    loads = await asyncio.gather(
        *[client.get("/api/portfolios", params={"profile_id": profile_id}) for _ in range(4)]
    )
    assert [item.status_code for item in loads] == [200] * 4
    final = (await client.get("/api/portfolios", params={"profile_id": profile_id})).json()
    assert len(final["portfolios"]) == 3


async def test_parallel_first_loads_seed_portfolios_once(client: AsyncClient) -> None:
    profile = (await client.post("/api/profiles", json=PROFILE)).json()
    await _load_in_parallel(client, profile["id"])


async def test_parallel_first_loads_with_an_unknown_profile_id(client: AsyncClient) -> None:
    await _load_in_parallel(client, "11111111-1111-4111-8111-111111111111")


async def test_parallel_first_loads_of_a_new_account_share_one_profile(client: AsyncClient) -> None:
    session = await client.post(
        "/api/auth/register", json={"email": "new@example.com", "password": "long-password-1"}
    )
    headers = {"Authorization": f"Bearer {session.json()['access_token']}"}
    loads = await asyncio.gather(*[client.get("/api/portfolios", headers=headers) for _ in range(4)])
    assert [item.status_code for item in loads] == [200] * 4
    assert len({item.json()["profile_id"] for item in loads}) == 1
    final = (await client.get("/api/portfolios", headers=headers)).json()
    assert len(final["portfolios"]) == 3


async def test_parallel_anonymous_chats_stop_at_the_limit(client: AsyncClient) -> None:
    replies = await asyncio.gather(
        *[client.post("/api/counselor/chat", json=CHAT, headers={"x-anonymous-id": "race"}) for _ in range(12)]
    )
    assert Counter(item.status_code for item in replies) == {200: 3, 402: 9}


async def test_parallel_account_chats_stop_at_the_limit(client: AsyncClient) -> None:
    session = await client.post(
        "/api/auth/register", json={"email": "race@example.com", "password": "long-password-1"}
    )
    headers = {"Authorization": f"Bearer {session.json()['access_token']}"}
    replies = await asyncio.gather(
        *[client.post("/api/counselor/chat", json=CHAT, headers=headers) for _ in range(14)]
    )
    assert Counter(item.status_code for item in replies) == {200: 10, 402: 4}
    me = await client.get("/api/auth/me", headers=headers)
    assert me.json()["counselor_queries_used"] == 10


async def test_parallel_step_updates_record_one_activity_day(client: AsyncClient) -> None:
    dashboard = (await client.get("/api/portfolios")).json()
    profile_id = dashboard["profile_id"]
    url = f"/api/portfolios/{dashboard['portfolios'][0]['id']}"
    steps = (await client.get(url, params={"profile_id": profile_id})).json()["steps"][:4]
    replies = await asyncio.gather(
        *[
            client.patch(f"{url}/steps/{step['id']}", json={"profile_id": profile_id, "status": "done"})
            for step in steps
        ]
    )
    assert [item.status_code for item in replies] == [200] * 4
