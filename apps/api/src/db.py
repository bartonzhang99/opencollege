from collections.abc import AsyncIterator

from sqlalchemy import MetaData, event
from sqlalchemy.engine.interfaces import DBAPIConnection
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import ConnectionPoolEntry

from src.config import normalize_database_url, settings


class Base(DeclarativeBase):
    # Every constraint gets a name, so that a later migration can change it. Primary and foreign
    # keys follow the names Postgres picks by default.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "%(table_name)s_%(column_0_name)s_fkey",
            "pk": "%(table_name)s_pkey",
        }
    )


def create_engine(database_url: str) -> AsyncEngine:
    database_url = normalize_database_url(database_url)
    if not database_url.startswith("sqlite"):
        return create_async_engine(database_url, echo=False, pool_pre_ping=True)
    sqlite = create_async_engine(
        database_url, echo=False, pool_pre_ping=True, connect_args={"check_same_thread": False}
    )
    event.listen(sqlite.sync_engine, "connect", _enforce_sqlite_foreign_keys)
    return sqlite


def _enforce_sqlite_foreign_keys(connection: DBAPIConnection, _record: ConnectionPoolEntry) -> None:
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


engine: AsyncEngine = create_engine(settings.sqlalchemy_database_url)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


def configure_engine(database_url: str) -> None:
    global engine, SessionLocal
    engine = create_engine(database_url)
    SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


async def init_db() -> None:
    from src.migrations import migration_connection, upgrade_to_head

    async with migration_connection(engine) as connection:
        await connection.run_sync(upgrade_to_head)
