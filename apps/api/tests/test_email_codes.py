"""Email confirmation and password reset."""

import asyncio
import json
import logging
import re
from collections.abc import Iterator
from datetime import timedelta

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update

from src import db as db_module
from src.api.deps import email_sender, google_auth_verifier
from src.config import Settings, settings
from src.integrations.email import EmailDeliveryError, EmailMessageDto, LogEmailSender
from src.integrations.google_auth.dtos import GoogleIdentityDto
from src.integrations.resend import ResendEmailWrapper
from src.main import app
from src.models.ids import utcnow
from src.modules.auth.models.email_code import EmailCode
from src.modules.auth.models.user import User

EMAIL = "student@example.com"
PASSWORD = "long-password-1"
NEW_PASSWORD = "long-password-2"


class FakeEmailSender:
    def __init__(self) -> None:
        self.sent: list[EmailMessageDto] = []
        self.is_down = False

    async def send(self, message: EmailMessageDto) -> None:
        if self.is_down:
            raise EmailDeliveryError("down")
        self.sent.append(message)

    def last_code(self) -> str:
        found = re.search(r"\b[0-9]{8}\b", self.sent[-1].text)
        assert found is not None
        return found.group()


@pytest.fixture
def mailbox() -> Iterator[FakeEmailSender]:
    fake = FakeEmailSender()
    app.dependency_overrides[email_sender] = lambda: fake
    yield fake
    app.dependency_overrides.pop(email_sender, None)


def wrong(code: str) -> str:
    return f"{(int(code) + 1) % 100_000_000:08d}"


async def register(client: AsyncClient, **extra: str) -> dict[str, str]:
    response = await client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD, **extra})
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def login_status(client: AsyncClient, password: str) -> int:
    response = await client.post("/api/auth/login", json={"email": EMAIL, "password": password})
    return response.status_code


async def verify(client: AsyncClient, headers: dict[str, str], code: str) -> httpx.Response:
    return await client.post("/api/auth/email/verify", json={"code": code}, headers=headers)


async def forgot(client: AsyncClient, email: str = EMAIL) -> httpx.Response:
    return await client.post("/api/auth/password/forgot", json={"email": email})


async def reset(client: AsyncClient, code: str, email: str = EMAIL) -> httpx.Response:
    return await client.post(
        "/api/auth/password/reset", json={"email": email, "code": code, "new_password": NEW_PASSWORD}
    )


async def age_codes(age: timedelta, **values: object) -> None:
    async with db_module.SessionLocal() as session:
        await session.execute(update(EmailCode).values(created_at=utcnow() - age, **values))
        await session.commit()


async def test_a_new_account_confirms_its_email(client: AsyncClient, mailbox: FakeEmailSender) -> None:
    headers = await register(client)
    assert mailbox.sent[-1].to == EMAIL
    assert (await client.get("/api/auth/me", headers=headers)).json()["email_verified"] is False

    code = mailbox.last_code()
    assert (await verify(client, headers, wrong(code))).status_code == 400
    confirmed = await verify(client, headers, code)
    assert confirmed.status_code == 200
    assert confirmed.json()["email_verified"] is True
    # Pressing the button twice is not an error, and no other email is sent.
    assert (await verify(client, headers, code)).status_code == 200
    assert (await client.post("/api/auth/email/send-code", headers=headers)).status_code == 204
    assert len(mailbox.sent) == 1


async def test_emails_use_the_language_of_the_account(client: AsyncClient, mailbox: FakeEmailSender) -> None:
    await register(client, preferred_locale="zh-Hans")
    assert "验证码" in mailbox.sent[-1].subject
    assert "15 分钟" in mailbox.sent[-1].text


async def test_five_wrong_codes_use_up_the_code(client: AsyncClient, mailbox: FakeEmailSender) -> None:
    headers = await register(client)
    code = mailbox.last_code()
    for _ in range(5):
        assert (await verify(client, headers, wrong(code))).status_code == 400
    assert (await verify(client, headers, code)).status_code == 400


async def test_a_new_code_replaces_the_last_one(client: AsyncClient, mailbox: FakeEmailSender) -> None:
    headers = await register(client)
    first = mailbox.last_code()
    limited = await client.post("/api/auth/email/send-code", headers=headers)
    assert limited.status_code == 429
    assert 0 < int(limited.headers["Retry-After"]) <= 60

    await age_codes(timedelta(minutes=2))
    assert (await client.post("/api/auth/email/send-code", headers=headers)).status_code == 204
    second = mailbox.last_code()
    if first != second:
        assert (await verify(client, headers, first)).status_code == 400
    assert (await verify(client, headers, second)).status_code == 200


async def test_an_expired_code_is_refused(client: AsyncClient, mailbox: FakeEmailSender) -> None:
    headers = await register(client)
    await age_codes(timedelta(minutes=16), expires_at=utcnow() - timedelta(minutes=1))
    assert (await verify(client, headers, mailbox.last_code())).status_code == 400


async def test_an_account_gets_five_codes_an_hour(client: AsyncClient, mailbox: FakeEmailSender) -> None:
    await register(client)
    for _ in range(7):
        assert (await forgot(client)).status_code == 204
        await age_codes(timedelta(minutes=2))
    assert len(mailbox.sent) == 1 + 5


async def test_an_account_gets_ten_codes_a_day(client: AsyncClient, mailbox: FakeEmailSender) -> None:
    await register(client)
    for _ in range(12):
        await forgot(client)
        await age_codes(timedelta(hours=2))
    assert len(mailbox.sent) == 1 + 10
    # A day later, the next code also deletes the old ones.
    await age_codes(timedelta(hours=25))
    await forgot(client)
    assert len(mailbox.sent) == 1 + 11
    async with db_module.SessionLocal() as session:
        assert (await session.execute(select(func.count()).select_from(EmailCode))).scalar_one() == 1


async def test_parallel_resets_use_a_code_once(client: AsyncClient, mailbox: FakeEmailSender) -> None:
    await register(client)
    await forgot(client)
    code = mailbox.last_code()
    answers = await asyncio.gather(reset(client, code), reset(client, code))
    assert sorted(answer.status_code for answer in answers) == [200, 400]


async def test_a_failed_email_is_reported_only_when_signed_in(
    client: AsyncClient, mailbox: FakeEmailSender
) -> None:
    mailbox.is_down = True
    headers = await register(client)
    await age_codes(timedelta(minutes=2))
    assert (await client.post("/api/auth/email/send-code", headers=headers)).status_code == 503
    assert (await forgot(client)).status_code == 204


async def test_reset_password_replaces_it_and_ends_other_sessions(
    client: AsyncClient, mailbox: FakeEmailSender
) -> None:
    headers = await register(client)
    assert (await forgot(client, "  Student@Example.com ")).status_code == 204
    code = mailbox.last_code()
    assert (await reset(client, wrong(code))).status_code == 400
    session = await reset(client, code)
    assert session.status_code == 200
    # The code came by email, so it confirms the email too.
    assert session.json()["user"]["email_verified"] is True

    assert (await client.get("/api/auth/me", headers=headers)).status_code == 401
    renewed = {"Authorization": f"Bearer {session.json()['access_token']}"}
    assert (await client.get("/api/auth/me", headers=renewed)).status_code == 200
    assert await login_status(client, PASSWORD) == 401
    assert await login_status(client, NEW_PASSWORD) == 200
    assert (await reset(client, code)).status_code == 400


async def test_reset_does_not_tell_whether_an_account_exists(
    client: AsyncClient, mailbox: FakeEmailSender
) -> None:
    await register(client)
    known, unknown = await forgot(client), await forgot(client, "nobody@example.com")
    assert (known.status_code, known.content) == (unknown.status_code, unknown.content)
    assert len(mailbox.sent) == 2
    bad = wrong(mailbox.last_code())
    known, unknown = await reset(client, bad), await reset(client, bad, "nobody@example.com")
    assert (known.status_code, known.json()) == (unknown.status_code, unknown.json())


async def test_a_code_works_only_for_its_purpose(client: AsyncClient, mailbox: FakeEmailSender) -> None:
    await register(client)
    assert (await reset(client, mailbox.last_code())).status_code == 400


async def google_sign_in(client: AsyncClient, email: str) -> httpx.Response:
    class FakeGoogle:
        def verify_id_token(self, token: str) -> GoogleIdentityDto:
            return GoogleIdentityDto(
                sub="google-1", email=email, email_verified=True, display_name=None, avatar_url=None
            )

    app.dependency_overrides[google_auth_verifier] = FakeGoogle
    try:
        return await client.post("/api/auth/google", json={"id_token": "x"})
    finally:
        app.dependency_overrides.pop(google_auth_verifier, None)


async def test_google_confirms_only_the_email_it_signed_in_with(
    client: AsyncClient, mailbox: FakeEmailSender
) -> None:
    await register(client)
    async with db_module.SessionLocal() as session:
        user = (await session.execute(select(User))).scalar_one()
        user.google_sub = "google-1"  # Linked earlier, before the Google account changed its email.
        await session.commit()
    signed_in = await google_sign_in(client, "renamed@example.com")
    assert signed_in.status_code == 200
    assert signed_in.json()["user"]["email_verified"] is False
    assert await login_status(client, PASSWORD) == 401


async def test_a_confirmed_account_keeps_its_password_after_google(
    client: AsyncClient, mailbox: FakeEmailSender
) -> None:
    headers = await register(client)
    await verify(client, headers, mailbox.last_code())
    assert (await google_sign_in(client, EMAIL)).status_code == 200
    assert (await client.get("/api/auth/me", headers=headers)).status_code == 200
    assert await login_status(client, PASSWORD) == 200


MESSAGE = EmailMessageDto(to=EMAIL, subject="123456 is your code", text="123456", html="<p>123456</p>")


async def send_through_resend(monkeypatch: pytest.MonkeyPatch, answer: httpx.Response) -> httpx.Request:
    requests: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return answer

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        "src.integrations.resend.wrapper.httpx.AsyncClient",
        lambda **options: real_client(transport=httpx.MockTransport(handle), **options),
    )
    sender = ResendEmailWrapper(api_key="key", sender="App <a@example.com>", base_url="https://resend.test/")
    await sender.send(MESSAGE)
    return requests[0]


async def test_resend_request(monkeypatch: pytest.MonkeyPatch) -> None:
    request = await send_through_resend(monkeypatch, httpx.Response(200, json={"id": "1"}))
    assert str(request.url) == "https://resend.test/emails"
    assert request.headers["Authorization"] == "Bearer key"
    assert json.loads(request.content) == {
        "from": "App <a@example.com>",
        "to": [EMAIL],
        "subject": MESSAGE.subject,
        "text": MESSAGE.text,
        "html": MESSAGE.html,
    }


async def test_resend_errors_do_not_contain_the_code(monkeypatch: pytest.MonkeyPatch) -> None:
    answer = httpx.Response(429, json={"name": "daily_quota_exceeded", "message": "123456"})
    with pytest.raises(EmailDeliveryError) as caught:
        await send_through_resend(monkeypatch, answer)
    assert str(caught.value) == "Resend answered 429 (daily_quota_exceeded)"


async def test_codes_reach_the_log_only_when_allowed(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.delenv("EMAIL_LOG_WITHOUT_KEY", raising=False)
    assert Settings(_env_file=None).email_log_without_key is False
    monkeypatch.setattr(settings, "resend_api_key", "")
    monkeypatch.setattr(settings, "email_log_without_key", True)
    with caplog.at_level(logging.WARNING):
        await email_sender().send(MESSAGE)
    assert "123456" in caplog.text
    monkeypatch.setattr(settings, "email_log_without_key", False)
    sender = email_sender()
    assert not isinstance(sender, LogEmailSender)
    with pytest.raises(EmailDeliveryError):
        await sender.send(MESSAGE)


async def test_one_visitor_has_a_daily_limit(
    client: AsyncClient, mailbox: FakeEmailSender, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "email_visitor_daily_limit", 1)
    assert (await forgot(client)).status_code == 204
    refused = await forgot(client)
    assert refused.status_code == 429
    assert int(refused.headers["Retry-After"]) > 3600


async def test_one_visitor_triggers_a_limited_number_of_emails(
    client: AsyncClient, mailbox: FakeEmailSender, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "email_visitor_hourly_limit", 2)
    monkeypatch.setattr(settings, "client_ip_header", "CF-Connecting-IP")
    client.headers["CF-Connecting-IP"] = "203.0.113.1"
    await register(client)
    # An unknown email counts too, or the limit would show which emails have an account.
    assert (await forgot(client, "nobody@example.com")).status_code == 204
    for email in (EMAIL, "nobody@example.com"):
        refused = await forgot(client, email)
        assert refused.status_code == 429
        assert 0 < int(refused.headers["Retry-After"]) <= 3600

    # Signing up still works, without the email.
    other = await client.post("/api/auth/register", json={"email": "b@example.com", "password": PASSWORD})
    assert other.status_code == 201
    assert [email.to for email in mailbox.sent] == [EMAIL]
    headers = {"Authorization": f"Bearer {other.json()['access_token']}"}
    assert (await client.post("/api/auth/email/send-code", headers=headers)).status_code == 429

    # Another visitor is not affected, and the refused request did not use up the account's minute.
    client.headers["CF-Connecting-IP"] = "203.0.113.2"
    assert (await client.post("/api/auth/email/send-code", headers=headers)).status_code == 204
    assert mailbox.sent[-1].to == "b@example.com"
