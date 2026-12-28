from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from src.config import normalize_database_url, settings


class Base(DeclarativeBase):
    pass


def create_engine(database_url: str) -> AsyncEngine:
    database_url = normalize_database_url(database_url)
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_async_engine(database_url, echo=False, pool_pre_ping=True, connect_args=connect_args)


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
    from src.migrations import upgrade_to_head

    async with engine.begin() as connection:
        await connection.run_sync(upgrade_to_head)
