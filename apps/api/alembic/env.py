from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from src.config import normalize_database_url, settings
from src.db import Base
from src.models import orm as _orm  # noqa: F401
from src.modules.application_plan import models as _application_plan_models  # noqa: F401
from src.modules.auth import models as _auth_models  # noqa: F401
from src.modules.data_platform import models as _data_platform_models  # noqa: F401
from src.modules.transfer_tracker import models as _transfer_models  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _sync_url() -> str:
    url = normalize_database_url(settings.database_url)
    return (
        url.replace("sqlite+aiosqlite://", "sqlite://")
        .replace("postgresql+asyncpg://", "postgresql://")
    )


def run_migrations_offline() -> None:
    context.configure(url=_sync_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = _sync_url()
    connectable = engine_from_config(configuration, prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
