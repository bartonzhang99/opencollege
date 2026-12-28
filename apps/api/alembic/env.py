import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import Connection

from src.config import settings
from src.db import Base, create_engine
from src.models.registry import load_models

config = context.config
load_models()


def _run(connection: Connection) -> None:
    # Batch mode rebuilds a table where SQLite cannot alter it in place.
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=connection.dialect.name == "sqlite",
    )
    with context.begin_transaction():
        context.run_migrations()


async def _run_from_command_line() -> None:
    engine = create_engine(settings.sqlalchemy_database_url)
    async with engine.begin() as connection:
        await connection.run_sync(_run)
    await engine.dispose()


if context.is_offline_mode():
    raise SystemExit("The baseline migration inspects the database, so --sql is not supported.")
elif "connection" in config.attributes:
    _run(config.attributes["connection"])
else:
    if config.config_file_name is not None:
        fileConfig(config.config_file_name)
    asyncio.run(_run_from_command_line())
