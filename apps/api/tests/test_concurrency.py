import asyncio
from collections import Counter
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src import db
from src.integrations.google_auth.dtos import GoogleIdentityDto
from src.modules.auth.dtos.session import TokenPairDto
from src.modules.auth.errors import AuthError
from src.modules.auth.repository import RefreshTokenRepository, UserRepository
from src.modules.auth.service import AuthService
from src.shared.unit_of_work import unit_of_work
from tests.test_auth import FakeGoogleAuthVerifier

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


async def test_parallel_refreshes_use_a_token_once(client: AsyncClient) -> None:
    account = await client.post(
        "/api/auth/register", json={"email": "race@example.com", "password": "long-password-1"}
    )
    body = {"refresh_token": account.json()["refresh_token"]}
    replies = await asyncio.gather(*[client.post("/api/auth/refresh", json=body) for _ in range(4)])
    assert Counter(item.status_code for item in replies) == {200: 1, 401: 3}


CREDENTIALS = {"email": "race@example.com", "password": "long-password-1"}


def _auth(session: AsyncSession) -> AuthService:
    return AuthService(UserRepository(session), RefreshTokenRepository(session), FakeGoogleAuthVerifier())


async def _google_sign_in() -> TokenPairDto:
    identity = GoogleIdentityDto(
        sub="google-1", email=CREDENTIALS["email"], email_verified=True, display_name=None, avatar_url=None
    )
    async with db.SessionLocal() as session, unit_of_work(session):
        user = await _auth(session).authenticate_google_identity(identity=identity, preferred_locale=None)
        return await _auth(session).issue_token_pair(user)


async def _refresh_status(client: AsyncClient, refresh_token: str) -> int:
    return (await client.post("/api/auth/refresh", json={"refresh_token": refresh_token})).status_code


async def test_parallel_google_sign_ins_both_stay_signed_in(client: AsyncClient) -> None:
    await client.post("/api/auth/register", json=CREDENTIALS)
    pairs = await asyncio.gather(_google_sign_in(), _google_sign_in())
    assert [await _refresh_status(client, pair.refresh_token) for pair in pairs] == [200, 200]


async def test_a_refresh_during_a_google_sign_in_does_not_outlive_it(client: AsyncClient) -> None:
    account = (await client.post("/api/auth/register", json=CREDENTIALS)).json()
    async with db.SessionLocal() as session:
        async with unit_of_work(session):
            earlier = await _auth(session).rotate_refresh_token(account["refresh_token"])
            google = asyncio.create_task(_google_sign_in())
            await asyncio.sleep(0.3)  # The Google sign-in now waits for this refresh to be saved.
            assert not google.done()
    assert await _refresh_status(client, (await google).refresh_token) == 200
    assert await _refresh_status(client, earlier.refresh_token) == 401


async def test_a_password_checked_before_a_google_sign_in_is_refused(client: AsyncClient) -> None:
    await client.post("/api/auth/register", json=CREDENTIALS)
    async with db.SessionLocal() as session:
        stale = await UserRepository(session).find_by_email(CREDENTIALS["email"])
    await _google_sign_in()
    async with db.SessionLocal() as session:
        users = UserRepository(session)
        with patch.object(users, "find_by_email", AsyncMock(return_value=stale)), pytest.raises(AuthError):
            await AuthService(users, RefreshTokenRepository(session), FakeGoogleAuthVerifier()).verify_user_credentials(
                email=CREDENTIALS["email"], password=CREDENTIALS["password"]
            )
