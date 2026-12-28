from collections.abc import AsyncIterator

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection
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


def _sqlite_password_hash_required(sync_connection: Connection) -> bool:
    rows = sync_connection.execute(text("PRAGMA table_info(users)")).mappings()
    for row in rows:
        if row["name"] == "password_hash":
            return bool(row["notnull"])
    return False


def _rebuild_sqlite_users_table(sync_connection: Connection, *, has_google_sub: bool) -> None:
    google_sub_select = "google_sub" if has_google_sub else "NULL"
    sync_connection.execute(text("PRAGMA foreign_keys=OFF"))
    sync_connection.execute(
        text(
            "CREATE TABLE users_google_auth_migration ("
            "id VARCHAR(36) NOT NULL PRIMARY KEY, "
            "email VARCHAR(320) NOT NULL, "
            "password_hash VARCHAR(255), "
            "google_sub VARCHAR(255), "
            "display_name VARCHAR(120), "
            "preferred_locale VARCHAR(16) NOT NULL, "
            "plan_tier VARCHAR(32) NOT NULL, "
            "counselor_queries_used INTEGER NOT NULL, "
            "is_active BOOLEAN NOT NULL, "
            "created_at DATETIME NOT NULL, "
            "updated_at DATETIME NOT NULL)"
        )
    )
    sync_connection.execute(
        text(
            "INSERT INTO users_google_auth_migration ("
            "id, email, password_hash, google_sub, display_name, preferred_locale, "
            "plan_tier, counselor_queries_used, is_active, created_at, updated_at) "
            "SELECT id, email, password_hash, "
            f"{google_sub_select}, "
            "display_name, preferred_locale, plan_tier, counselor_queries_used, "
            "is_active, created_at, updated_at FROM users"
        )
    )
    sync_connection.execute(text("DROP TABLE users"))
    sync_connection.execute(text("ALTER TABLE users_google_auth_migration RENAME TO users"))
    sync_connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON users (email)"))
    sync_connection.execute(
        text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_google_sub ON users (google_sub)")
    )
    sync_connection.execute(text("PRAGMA foreign_keys=ON"))


def _ensure_user_google_auth_schema(sync_connection: Connection) -> None:
    inspector = inspect(sync_connection)
    if "users" not in inspector.get_table_names():
        return
    columns = {column["name"]: column for column in inspector.get_columns("users")}
    dialect = sync_connection.dialect.name
    has_google_sub = "google_sub" in columns
    password_column = columns.get("password_hash")
    password_required = bool(password_column and not password_column.get("nullable", True))

    if dialect == "sqlite":
        password_required = password_required or _sqlite_password_hash_required(sync_connection)
        if password_required:
            _rebuild_sqlite_users_table(sync_connection, has_google_sub=has_google_sub)
            return
        if not has_google_sub:
            sync_connection.execute(text("ALTER TABLE users ADD COLUMN google_sub VARCHAR(255)"))
        sync_connection.execute(
            text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_google_sub ON users (google_sub)")
        )
        return

    if not has_google_sub:
        sync_connection.execute(text("ALTER TABLE users ADD COLUMN google_sub VARCHAR(255)"))
    if password_required:
        sync_connection.execute(text("ALTER TABLE users ALTER COLUMN password_hash DROP NOT NULL"))
    sync_connection.execute(
        text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_google_sub ON users (google_sub)")
    )


def _ensure_data_platform_columns(sync_connection: Connection) -> None:
    inspector = inspect(sync_connection)
    tables = set(inspector.get_table_names())
    if "data_releases" in tables:
        columns = {column["name"] for column in inspector.get_columns("data_releases")}
        if "content_hash" not in columns:
            sync_connection.execute(text("ALTER TABLE data_releases ADD COLUMN content_hash VARCHAR(64)"))
    if "institution_claims" in tables:
        columns = {column["name"] for column in inspector.get_columns("institution_claims")}
        if "verified_at" not in columns:
            sync_connection.execute(text("ALTER TABLE institution_claims ADD COLUMN verified_at VARCHAR(32)"))


async def init_db() -> None:
    from src.models import orm as _orm  # noqa: F401
    from src.modules.application_plan import models as _application_plan_models  # noqa: F401
    from src.modules.auth import models as _auth_models  # noqa: F401
    from src.modules.portfolios import models as _portfolio_models  # noqa: F401
    from src.modules.data_platform import models as _data_platform_models  # noqa: F401
    from src.modules.transfer_tracker import models as _transfer_models  # noqa: F401

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
        await connection.run_sync(_ensure_legacy_columns)
        await connection.run_sync(_ensure_user_google_auth_schema)
        await connection.run_sync(_ensure_data_platform_columns)
        from src.schema_migrate import normalize_legacy_plan_collections

        await connection.run_sync(normalize_legacy_plan_collections)
