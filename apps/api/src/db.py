from collections.abc import AsyncIterator

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from src.config import settings


class Base(DeclarativeBase):
    pass


def create_engine(database_url: str) -> AsyncEngine:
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


def _ensure_legacy_columns(sync_connection: Connection) -> None:
    inspector = inspect(sync_connection)
    tables = set(inspector.get_table_names())
    if "student_profiles" not in tables:
        return
    columns = {column["name"] for column in inspector.get_columns("student_profiles")}
    if "user_id" in columns:
        return
    sync_connection.execute(text("ALTER TABLE student_profiles ADD COLUMN user_id VARCHAR(36)"))
    sync_connection.execute(
        text("CREATE INDEX IF NOT EXISTS ix_student_profiles_user_id ON student_profiles (user_id)")
    )


async def init_db() -> None:
    from src.models import orm as _orm  # noqa: F401
    from src.modules.auth import models as _auth_models  # noqa: F401

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
        await connection.run_sync(_ensure_legacy_columns)
