from collections.abc import Iterator

import pytest
from httpx import AsyncClient
from sqlalchemy import select, text

from src import db as db_module
from src.api.deps import google_auth_verifier
from src.config import settings
from src.integrations.google_auth.dtos import GoogleIdentityDto
from src.integrations.google_auth.exceptions import GoogleTokenVerificationError
from src.main import app
from src.modules.auth.models.user import User
from src.modules.auth.tokens import create_access_token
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


class FakeGoogleAuthVerifier:
    def __init__(self) -> None:
        self.identities: dict[str, GoogleIdentityDto] = {}
        self.error: Exception | None = None

    def verify_id_token(self, token: str) -> GoogleIdentityDto:
        if self.error is not None:
            raise self.error
        identity = self.identities.get(token)
        if identity is None:
            raise GoogleTokenVerificationError()
        return identity


@pytest.fixture
def google_verifier() -> Iterator[FakeGoogleAuthVerifier]:
    fake = FakeGoogleAuthVerifier()
    app.dependency_overrides[google_auth_verifier] = lambda: fake
    yield fake
    app.dependency_overrides.pop(google_auth_verifier, None)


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
async def test_claim_anonymous_profile_on_register(client: AsyncClient) -> None:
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


async def _visit_then_login(client: AsyncClient) -> tuple[str, dict]:
    visited = await client.post("/api/profiles", json=UNDERGRAD_PROFILE)
    profile_id = visited.json()["id"]
    login = await client.post(
        "/api/auth/login",
        json={
            "email": "student@example.com",
            "password": "correct-horse",
            "claim_profile_id": profile_id,
        },
    )
    assert login.status_code == 200, login.text
    return profile_id, login.json()["user"]


@pytest.mark.asyncio
async def test_login_claims_a_profile_for_an_account_without_one(client: AsyncClient) -> None:
    await register(client)
    visited_id, user = await _visit_then_login(client)
    assert user["profile_id"] == visited_id


@pytest.mark.asyncio
async def test_login_keeps_the_profile_the_account_already_has(client: AsyncClient) -> None:
    own = await client.post("/api/profiles", json=UNDERGRAD_PROFILE)
    own_id = own.json()["id"]
    await register(client, claim_profile_id=own_id)
    _, user = await _visit_then_login(client)
    assert user["profile_id"] == own_id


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
                "payload TEXT NOT NULL, "
                "created_at DATETIME NOT NULL, "
                "updated_at DATETIME NOT NULL)"
            )
        )
    await init_db()
    async with db_module.engine.begin() as connection:
        rows = await connection.execute(text("PRAGMA table_info(student_profiles)"))
        columns = {row[1] for row in rows}
    assert "user_id" in columns


def _google_identity(
    *,
    sub: str = "google-sub-1",
    email: str = "google.student@example.com",
    email_verified: bool = True,
    display_name: str | None = "Google Lin",
    avatar_url: str | None = "https://example.com/avatar.png",
) -> GoogleIdentityDto:
    return GoogleIdentityDto(
        sub=sub,
        email=email,
        email_verified=email_verified,
        display_name=display_name,
        avatar_url=avatar_url,
    )


@pytest.mark.asyncio
async def test_google_login_creates_user_and_claims_profile(
    client: AsyncClient,
    google_verifier: FakeGoogleAuthVerifier,
) -> None:
    created = await client.post("/api/profiles", json=UNDERGRAD_PROFILE)
    assert created.status_code == 201
    profile_id = created.json()["id"]
    google_verifier.identities["google-id-token"] = _google_identity()

    response = await client.post(
        "/api/auth/google",
        json={
            "id_token": "google-id-token",
            "claim_profile_id": profile_id,
            "preferred_locale": "zh-Hans",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["email"] == "google.student@example.com"
    assert body["user"]["display_name"] == "Google Lin"
    assert body["user"]["preferred_locale"] == "zh-Hans"
    assert body["user"]["plan_tier"] == "free"
    assert body["user"]["profile_id"] == profile_id
    assert "password_hash" not in body["user"]
    assert "google_sub" not in body["user"]

    async with db_module.SessionLocal() as db_session:
        user = (
            await db_session.execute(select(User).where(User.email == "google.student@example.com"))
        ).scalar_one()
        assert user.google_sub == "google-sub-1"
        assert user.password_hash is None


@pytest.mark.asyncio
async def test_google_login_takes_over_an_unverified_password_account(
    client: AsyncClient,
    google_verifier: FakeGoogleAuthVerifier,
) -> None:
    registered = await register(client)
    google_verifier.identities["link-token"] = _google_identity(
        sub="google-sub-linked",
        email="student@example.com",
        display_name="Lin",
    )

    response = await client.post("/api/auth/google", json={"id_token": "link-token"})
    assert response.status_code == 200, response.text
    assert response.json()["user"]["id"] == registered["user"]["id"]
    assert response.json()["user"]["email"] == "student@example.com"

    async with db_module.SessionLocal() as db_session:
        user = (await db_session.execute(select(User).where(User.email == "student@example.com"))).scalar_one()
        assert user.google_sub == "google-sub-linked"
        assert user.password_hash is None

    old_access = await client.get("/api/auth/me", headers=auth_header(registered["access_token"]))
    assert old_access.status_code == 401
    old_refresh = await client.post("/api/auth/refresh", json={"refresh_token": registered["refresh_token"]})
    assert old_refresh.status_code == 401
    me = await client.get("/api/auth/me", headers=auth_header(response.json()["access_token"]))
    assert me.status_code == 200
    renewed = await client.post("/api/auth/refresh", json={"refresh_token": response.json()["refresh_token"]})
    assert renewed.status_code == 200
    again = await client.post("/api/auth/google", json={"id_token": "link-token"})
    assert again.status_code == 200
    me = await client.get("/api/auth/me", headers=auth_header(renewed.json()["access_token"]))
    assert me.status_code == 200, "a later Google sign-in must not end other sessions"

    password_login = await client.post(
        "/api/auth/login",
        json={"email": "student@example.com", "password": "correct-horse"},
    )
    assert password_login.status_code == 401


@pytest.mark.asyncio
async def test_google_login_cleans_an_account_linked_with_its_password(
    client: AsyncClient,
    google_verifier: FakeGoogleAuthVerifier,
) -> None:
    registered = await register(client)
    async with db_module.SessionLocal() as db_session:
        user = await db_session.get(User, registered["user"]["id"])
        assert user is not None
        user.google_sub = "google-sub-old"
        await db_session.commit()
    google_verifier.identities["old-link"] = _google_identity(sub="google-sub-old", email="student@example.com")
    response = await client.post("/api/auth/google", json={"id_token": "old-link"})
    assert response.status_code == 200, response.text

    login = await client.post(
        "/api/auth/login", json={"email": "student@example.com", "password": "correct-horse"}
    )
    access = await client.get("/api/auth/me", headers=auth_header(registered["access_token"]))
    refresh = await client.post("/api/auth/refresh", json={"refresh_token": registered["refresh_token"]})
    assert (login.status_code, access.status_code, refresh.status_code) == (401, 401, 401)
    me = await client.get("/api/auth/me", headers=auth_header(response.json()["access_token"]))
    assert me.status_code == 200


@pytest.mark.asyncio
async def test_google_only_user_password_login_returns_401(
    client: AsyncClient,
    google_verifier: FakeGoogleAuthVerifier,
) -> None:
    google_verifier.identities["google-only"] = _google_identity()
    created = await client.post("/api/auth/google", json={"id_token": "google-only"})
    assert created.status_code == 200

    password_login = await client.post(
        "/api/auth/login",
        json={"email": "google.student@example.com", "password": "correct-horse"},
    )
    missing = await client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "correct-horse"},
    )
    assert password_login.status_code == 401
    assert missing.status_code == 401
    assert password_login.json()["detail"] == missing.json()["detail"]
    assert password_login.json()["detail"] == "Invalid email or password"


@pytest.mark.asyncio
async def test_invalid_or_unverified_google_token_returns_401(
    client: AsyncClient,
    google_verifier: FakeGoogleAuthVerifier,
) -> None:
    invalid = await client.post("/api/auth/google", json={"id_token": "not-a-real-token"})
    assert invalid.status_code == 401
    assert invalid.json()["detail"] == "Invalid Google credential"

    google_verifier.identities["unverified"] = _google_identity(email_verified=False)
    unverified = await client.post("/api/auth/google", json={"id_token": "unverified"})
    assert unverified.status_code == 401
    assert unverified.json()["detail"] == "Invalid Google credential"


@pytest.mark.asyncio
async def test_missing_google_client_id_returns_503(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "google_client_id", "")
    response = await client.post("/api/auth/google", json={"id_token": "any-token"})
    assert response.status_code == 503
    assert response.json()["detail"] == "Google sign-in is not configured"


@pytest.mark.asyncio
async def test_legacy_sqlite_users_gain_google_sub_and_nullable_password(tmp_path) -> None:
    database_url = f"sqlite+aiosqlite:///{tmp_path / 'legacy-users.db'}"
    from src.db import configure_engine, init_db

    await db_module.engine.dispose()
    configure_engine(database_url)
    async with db_module.engine.begin() as connection:
        await connection.execute(
            text(
                "CREATE TABLE users ("
                "id VARCHAR(36) PRIMARY KEY, "
                "email VARCHAR(320) NOT NULL, "
                "password_hash VARCHAR(255) NOT NULL, "
                "display_name VARCHAR(120), "
                "preferred_locale VARCHAR(16) NOT NULL, "
                "plan_tier VARCHAR(32) NOT NULL, "
                "counselor_queries_used INTEGER NOT NULL, "
                "is_active BOOLEAN NOT NULL, "
                "created_at DATETIME NOT NULL, "
                "updated_at DATETIME NOT NULL)"
            )
        )
        await connection.execute(
            text(
                "INSERT INTO users ("
                "id, email, password_hash, display_name, preferred_locale, plan_tier, "
                "counselor_queries_used, is_active, created_at, updated_at) VALUES ("
                "'user-1', 'legacy@example.com', 'hash', 'Legacy', 'en', 'free', "
                "0, 1, '2026-01-01', '2026-01-01')"
            )
        )
    await init_db()
    async with db_module.engine.begin() as connection:
        rows = await connection.execute(text("PRAGMA table_info(users)"))
        columns = {row[1]: row for row in rows}
        stored = await connection.execute(text("SELECT email, password_hash, google_sub FROM users"))
        user_row = stored.one()
    assert "google_sub" in columns
    assert columns["password_hash"][3] == 0
    assert user_row[0] == "legacy@example.com"
    assert user_row[1] == "hash"
    assert user_row[2] is None


NEW_PORTFOLIO = {
    "name": "UCs",
    "pathway": "ca_cc_transfer",
    "entry_term": "Fall 2027",
    "major_slug": "computer-science",
    "school_ids": ["uc-berkeley"],
    "cc_id": "de-anza",
}
OPTIONAL_SIGN_IN_ROUTES = [
    ("GET", "/api/transfer-tracker/plan", None),
    ("GET", "/api/plan", None),
    ("POST", "/api/portfolios", NEW_PORTFOLIO),
]


async def _expired_token(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> str:
    user_id = (await register(client))["user"]["id"]
    with monkeypatch.context() as patch:
        patch.setattr(settings, "jwt_access_token_expire_minutes", -1)
        return create_access_token(user_id, token_version=0)


async def _deactivated_user_token(client: AsyncClient) -> str:
    registered = await register(client)
    async with db_module.SessionLocal() as session:
        user = await session.get(User, registered["user"]["id"])
        assert user is not None
        user.is_active = False
        await session.commit()
    return registered["access_token"]


@pytest.mark.asyncio
@pytest.mark.parametrize(("method", "path", "body"), OPTIONAL_SIGN_IN_ROUTES)
async def test_optional_sign_in_rejects_bad_tokens_and_accepts_no_token(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    path: str,
    body: dict[str, object] | None,
) -> None:
    signed_out = await client.request(method, path, json=body)
    assert signed_out.is_success, signed_out.text

    bad_tokens = {
        "malformed": "not-a-token",
        "expired": await _expired_token(client, monkeypatch),
    }
    for reason, token in bad_tokens.items():
        response = await client.request(method, path, json=body, headers=auth_header(token))
        assert response.status_code == 401, reason


@pytest.mark.asyncio
async def test_optional_sign_in_rejects_a_deactivated_user(client: AsyncClient) -> None:
    token = await _deactivated_user_token(client)
    response = await client.get("/api/transfer-tracker/plan", headers=auth_header(token))
    assert response.status_code == 401
