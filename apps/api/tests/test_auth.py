import pytest
from httpx import AsyncClient
from sqlalchemy import select, text

from src import db as db_module
from src.modules.auth.models.user import User
from src.schemas.auth import ANONYMOUS_COUNSELOR_QUOTA, FREE_COUNSELOR_QUOTA


REGISTER_PAYLOAD = {
    "email": "   Student@Example.COM ",
    "password": "correct-horse",
    "display_name": "Lin",
    "preferred_locale": "zh-Hans",
}

UNDERGRAD_PROFILE = {
    "track": "undergrad",
    "currentGrade": 11,
    "gpa": 3.86,
    "intendedMajor": "computer-science",
    "english": {"kind": "toefl", "score": 108},
    "annualBudgetUsd": 80000,
    "targetSchoolIds": ["stanford", "uc-berkeley"],
}


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def register(client: AsyncClient, **overrides: object) -> dict:
    payload = {**REGISTER_PAYLOAD, **overrides}
    response = await client.post("/api/auth/register", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.asyncio
async def test_register_returns_tokens_and_normalized_user(client: AsyncClient) -> None:
    body = await register(client)
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert "password" not in body
    assert "password_hash" not in body["user"]
    assert body["user"]["email"] == "student@example.com"
    assert body["user"]["display_name"] == "Lin"
    assert body["user"]["preferred_locale"] == "zh-Hans"
    assert body["user"]["plan_tier"] == "free"
    assert body["user"]["counselor_queries_used"] == 0
    assert body["user"]["counselor_quota_limit"] == FREE_COUNSELOR_QUOTA
    assert body["user"]["profile_id"] is None


@pytest.mark.asyncio
async def test_register_duplicate_email_returns_409(client: AsyncClient) -> None:
    await register(client)
    response = await client.post(
        "/api/auth/register",
        json={"email": "student@example.com", "password": "another-password"},
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_login_and_invalid_password(client: AsyncClient) -> None:
    await register(client)
    ok = await client.post(
        "/api/auth/login",
        json={"email": "STUDENT@example.com", "password": "correct-horse"},
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["email"] == "student@example.com"

    bad = await client.post(
        "/api/auth/login",
        json={"email": "student@example.com", "password": "wrong-password"},
    )
    missing = await client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "wrong-password"},
    )
    assert bad.status_code == 401
    assert missing.status_code == 401
    assert bad.json()["detail"] == missing.json()["detail"]


@pytest.mark.asyncio
async def test_refresh_rotates_and_rejects_old_token(client: AsyncClient) -> None:
    session = await register(client)
    refreshed = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": session["refresh_token"]},
    )
    assert refreshed.status_code == 200
    next_tokens = refreshed.json()
    assert next_tokens["access_token"]
    assert next_tokens["refresh_token"] != session["refresh_token"]

    reused = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": session["refresh_token"]},
    )
    assert reused.status_code == 401

    me = await client.get("/api/auth/me", headers=auth_header(next_tokens["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "student@example.com"


@pytest.mark.asyncio
async def test_logout_revokes_refresh_token(client: AsyncClient) -> None:
    session = await register(client)
    logout = await client.post(
        "/api/auth/logout",
        json={"refresh_token": session["refresh_token"]},
    )
    assert logout.status_code == 204
    reused = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": session["refresh_token"]},
    )
    assert reused.status_code == 401


@pytest.mark.asyncio
async def test_me_requires_bearer_token(client: AsyncClient) -> None:
    missing = await client.get("/api/auth/me")
    assert missing.status_code == 401
    invalid = await client.get("/api/auth/me", headers=auth_header("not-a-token"))
    assert invalid.status_code == 401

    session = await register(client)
    me = await client.get("/api/auth/me", headers=auth_header(session["access_token"]))
    assert me.status_code == 200
    payload = me.json()
    assert payload["plan_tier"] == "free"
    assert payload["counselor_quota_limit"] == 10
    assert "password_hash" not in payload


@pytest.mark.asyncio
async def test_claim_anonymous_profile_on_register_and_login(client: AsyncClient) -> None:
    created = await client.post("/api/profiles", json=UNDERGRAD_PROFILE)
    assert created.status_code == 201
    profile_id = created.json()["id"]
    assert created.json()["user_id"] is None

    registered = await register(client, claim_profile_id=profile_id)
    assert registered["user"]["profile_id"] == profile_id

    me = await client.get("/api/auth/me", headers=auth_header(registered["access_token"]))
    assert me.json()["profile_id"] == profile_id

    restored = await client.get(
        "/api/profiles/me",
        headers=auth_header(registered["access_token"]),
    )
    assert restored.status_code == 200
    assert restored.json()["profile"]["intendedMajor"] == "computer-science"

    other = await client.post("/api/profiles", json=UNDERGRAD_PROFILE)
    other_id = other.json()["id"]
    login = await client.post(
        "/api/auth/login",
        json={
            "email": "student@example.com",
            "password": "correct-horse",
            "claim_profile_id": other_id,
        },
    )
    assert login.status_code == 200
    claimed = await client.get(f"/api/profiles/{other_id}", headers=auth_header(login.json()["access_token"]))
    assert claimed.status_code == 200
    assert claimed.json()["user_id"] == login.json()["user"]["id"]


@pytest.mark.asyncio
async def test_authenticated_profile_save_links_user(client: AsyncClient) -> None:
    session = await register(client)
    saved = await client.post(
        "/api/profiles",
        json=UNDERGRAD_PROFILE,
        headers=auth_header(session["access_token"]),
    )
    assert saved.status_code == 201
    assert saved.json()["user_id"] == session["user"]["id"]
    me = await client.get("/api/auth/me", headers=auth_header(session["access_token"]))
    assert me.json()["profile_id"] == saved.json()["id"]


@pytest.mark.asyncio
async def test_free_tier_counselor_quota_and_paid_bypass(client: AsyncClient) -> None:
    session = await register(client)
    headers = auth_header(session["access_token"])

    async with db_module.SessionLocal() as db_session:
        user = (await db_session.execute(select(User).where(User.email == "student@example.com"))).scalar_one()
        user.counselor_queries_used = FREE_COUNSELOR_QUOTA
        await db_session.commit()

    blocked = await client.post(
        "/api/counselor/chat",
        json={"message": "What is on the F-1 visa checklist?", "locale": "en"},
        headers=headers,
    )
    assert blocked.status_code == 402
    detail = blocked.json()["detail"]
    assert detail["code"] == "counselor_quota_exceeded"
    assert detail["plan_tier"] == "free"
    assert detail["counselor_quota_limit"] == FREE_COUNSELOR_QUOTA
    assert detail["upgrade_required"] is True

    async with db_module.SessionLocal() as db_session:
        user = (await db_session.execute(select(User).where(User.email == "student@example.com"))).scalar_one()
        user.plan_tier = "pro_monthly"
        user.counselor_queries_used = FREE_COUNSELOR_QUOTA + 5
        await db_session.commit()

    paid = await client.post(
        "/api/counselor/chat",
        json={"message": "What is on the F-1 visa checklist?", "locale": "en"},
        headers=headers,
    )
    assert paid.status_code == 200
    assert "I-20" in paid.json()["answer"]

    me = await client.get("/api/auth/me", headers=headers)
    assert me.json()["plan_tier"] == "pro_monthly"
    assert me.json()["counselor_quota_limit"] is None


@pytest.mark.asyncio
async def test_free_user_counselor_usage_increments(client: AsyncClient) -> None:
    session = await register(client)
    headers = auth_header(session["access_token"])
    first = await client.post(
        "/api/counselor/chat",
        json={"message": "What is on the F-1 visa checklist?", "locale": "en"},
        headers=headers,
    )
    assert first.status_code == 200
    me = await client.get("/api/auth/me", headers=headers)
    assert me.json()["counselor_queries_used"] == 1


@pytest.mark.asyncio
async def test_anonymous_counselor_try_first_quota(client: AsyncClient) -> None:
    headers = {"X-Anonymous-Id": "try-first-device"}
    for _ in range(ANONYMOUS_COUNSELOR_QUOTA):
        response = await client.post(
            "/api/counselor/chat",
            json={"message": "What is on the F-1 visa checklist?", "locale": "en"},
            headers=headers,
        )
        assert response.status_code == 200
    blocked = await client.post(
        "/api/counselor/chat",
        json={"message": "What is on the F-1 visa checklist?", "locale": "en"},
        headers=headers,
    )
    assert blocked.status_code == 402
    assert blocked.json()["detail"]["plan_tier"] == "anonymous"


@pytest.mark.asyncio
async def test_legacy_sqlite_adds_user_id_column(tmp_path) -> None:
    database_url = f"sqlite+aiosqlite:///{tmp_path / 'legacy.db'}"
    from src.db import configure_engine, init_db

    await db_module.engine.dispose()
    configure_engine(database_url)
    async with db_module.engine.begin() as connection:
        await connection.execute(
            text(
                "CREATE TABLE student_profiles ("
                "id VARCHAR(36) PRIMARY KEY, "
                "payload TEXT NOT NULL)"
            )
        )
    await init_db()
    async with db_module.engine.begin() as connection:
        rows = await connection.execute(text("PRAGMA table_info(student_profiles)"))
        columns = {row[1] for row in rows}
    assert "user_id" in columns
