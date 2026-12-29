from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession


@asynccontextmanager
async def unit_of_work(session: AsyncSession) -> AsyncIterator[None]:
    """Commit when the block ends, and roll back if anything in it fails.

    A cancelled request skips this rollback. Closing the session rolls it back instead.
    """
    try:
        yield
        await session.commit()
    except Exception:
        await session.rollback()
        raise
