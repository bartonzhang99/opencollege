"""A write is saved as a whole or not at all, and only `unit_of_work` decides which."""

import ast
from pathlib import Path

from httpx import AsyncClient
from sqlalchemy import select

from src import db
from src.modules.portfolios.models.portfolio import PortfolioStepRecord, SchoolPortfolioRecord

SRC = Path(__file__).parents[1] / "src"
# Places that end a transaction themselves, and why.
MAY_COMMIT = {
    "shared/unit_of_work.py": "the one shared place",
    "main.py": "startup cleanup, outside any request",
    "seed.py": "startup, outside any request",
    "migrations.py": "Alembic's own connection",
    "modules/data_platform/orchestrator.py": "keeps the record of a blocked release after discarding its claims",
}
TRANSFER = {"cc_id": "de-anza", "major_slug": "computer-science", "target_school_ids": ["uc-davis", "sjsu"]}


def test_only_unit_of_work_ends_a_transaction() -> None:
    found = {
        str(path.relative_to(SRC))
        for path in SRC.rglob("*.py")
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.Attribute) and node.attr in {"commit", "rollback"}
    }
    assert found == set(MAY_COMMIT), "Use `unit_of_work` from src/shared/unit_of_work.py"


async def _transfer_student(client: AsyncClient) -> tuple[str, str]:
    """A student whose saved units finish a portfolio step that is not marked as done yet."""
    setup = await client.post("/api/plan/setup", json={"pathway": "ca_cc_transfer", "entry_term": "Fall 2028", **TRANSFER})
    profile_id = setup.json()["profile_id"]
    dashboard = (await client.get("/api/portfolios", params={"profile_id": profile_id})).json()
    progress = {"profile_id": profile_id, "current_gpa": 3.6, "completed_transferable_units": 60, **TRANSFER}
    saved = await client.put("/api/transfer-tracker/progress", json=progress)
    assert saved.status_code == 200, saved.text
    return profile_id, dashboard["portfolios"][0]["id"]


async def _finished_steps(portfolio_id: str) -> list[str | None]:
    async with db.SessionLocal() as session:
        steps = await session.execute(
            select(PortfolioStepRecord.template_key).where(
                PortfolioStepRecord.portfolio_id == portfolio_id, PortfolioStepRecord.status == "done"
            )
        )
        return list(steps.scalars())


async def test_a_refused_change_saves_nothing(client: AsyncClient) -> None:
    profile_id, portfolio_id = await _transfer_student(client)
    refused = await client.post(
        f"/api/portfolios/{portfolio_id}/schools", json={"profile_id": profile_id, "school_id": "missing"}
    )
    assert 400 <= refused.status_code < 500, refused.text
    assert await _finished_steps(portfolio_id) == []
    opened = await client.get(f"/api/portfolios/{portfolio_id}", params={"profile_id": profile_id})
    assert opened.status_code == 200
    assert await _finished_steps(portfolio_id) == ["transfer-units"]


async def test_opening_a_guest_portfolio_after_sign_up_keeps_it(client: AsyncClient) -> None:
    profile_id = (await client.get("/api/portfolios")).json()["profile_id"]
    portfolio_id = (await client.get("/api/portfolios", params={"profile_id": profile_id})).json()["portfolios"][0]["id"]
    account = await client.post("/api/auth/register", json={"email": "a@example.com", "password": "long-password-1"})
    headers = {"Authorization": f"Bearer {account.json()['access_token']}"}
    opened = await client.get(f"/api/portfolios/{portfolio_id}", params={"profile_id": profile_id}, headers=headers)
    assert opened.status_code == 200, opened.text
    async with db.SessionLocal() as session:
        owner = await session.scalar(select(SchoolPortfolioRecord.user_id).where(SchoolPortfolioRecord.id == portfolio_id))
        assert owner == account.json()["user"]["id"]
