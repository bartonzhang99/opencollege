import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

logger = logging.getLogger(__name__)

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"
MIGRATION_LOCK_ID = 7_203_451


@asynccontextmanager
async def migration_connection(engine: AsyncEngine) -> AsyncIterator[AsyncConnection]:
    """Open one transaction for migrations.

    To change a table, SQLite copies it and drops the original. With foreign keys enforced, that
    drop would delete the rows that refer to it, so enforcement is off until the commit. The check
    just before the commit finds any row that enforcement would have refused.
    """
    is_sqlite = engine.dialect.name == "sqlite"
    async with engine.connect() as connection:
        if is_sqlite:
            await connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            await connection.commit()
        try:
            async with connection.begin():
                if is_sqlite:
                    # Python's driver only opens a transaction for row changes, so without this a
                    # failed migration would keep the tables it had already changed.
                    await connection.exec_driver_sql("BEGIN IMMEDIATE")
                yield connection
                if is_sqlite:
                    orphans = (await connection.exec_driver_sql("PRAGMA foreign_key_check")).all()
                    if orphans:
                        tables = ", ".join(sorted({f"{row[0]} -> {row[2]}" for row in orphans}))
                        raise RuntimeError(f"Rows refer to missing rows, so nothing was migrated: {tables}")
        finally:
            if is_sqlite:
                await connection.exec_driver_sql("PRAGMA foreign_keys=ON")
                await connection.commit()


def upgrade_to_head(connection: Connection) -> None:
    """Apply pending migrations inside the caller's transaction."""
    config = Config(str(ALEMBIC_INI))
    config.attributes["connection"] = connection
    if connection.dialect.name == "postgresql":
        # Workers that start together take turns. The lock ends with the transaction.
        connection.execute(text("SELECT pg_advisory_xact_lock(:id)"), {"id": MIGRATION_LOCK_ID})
    current = MigrationContext.configure(connection).get_current_revision()
    known = {script.revision for script in ScriptDirectory.from_config(config).walk_revisions()}
    if current is not None and current not in known:
        # This is an older release running after a rollback. Migrations stay readable by the
        # release before them, so keep serving instead of failing to start.
        logger.warning("Database revision %s is newer than this release. Skipping migrations.", current)
        return
    command.upgrade(config, "head")
