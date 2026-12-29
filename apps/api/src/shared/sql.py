from typing import Any

from sqlalchemy import update
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.entity import BaseEntity
from src.shared.history import SKIP_HISTORY


def upsert(session: AsyncSession, model: type[Any]) -> Any:
    """Return an INSERT that supports `on_conflict_do_*` and `returning` on SQLite and Postgres."""
    dialect = session.get_bind().dialect.name
    if dialect == "postgresql":
        return postgresql.insert(model)
    if dialect == "sqlite":
        return sqlite.insert(model)
    raise NotImplementedError(f"Upsert is not supported on {dialect}")


async def lock_row[EntityT: BaseEntity](session: AsyncSession, model: type[EntityT], entity_id: str) -> EntityT | None:
    """Read a row as it is now, and hold it until the transaction ends.

    SQLite has no SELECT ... FOR UPDATE. An UPDATE that changes nothing takes the row lock on
    Postgres and the write lock on SQLite. It keeps `updated_at`, which would otherwise move.
    """
    result = await session.execute(
        update(model)
        .where(model.id == entity_id)
        .values(updated_at=model.updated_at)
        .returning(model)
        .execution_options(synchronize_session=False, populate_existing=True, **SKIP_HISTORY)
    )
    return result.scalar_one_or_none()
