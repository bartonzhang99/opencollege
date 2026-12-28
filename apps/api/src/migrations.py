import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, text

logger = logging.getLogger(__name__)

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"
MIGRATION_LOCK_ID = 7_203_451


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
