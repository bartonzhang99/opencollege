"""Rules from AGENTS.md that every ORM model must follow."""

import re

import pytest
from sqlalchemy import CheckConstraint, Connection, Table, inspect

from src import db
from src.db import Base
from src.models.registry import load_models
from src.shared.entity import AppendOnlyEntity, BaseEntity
from src.shared.history import HistoryTracked

load_models()
TABLES = list(Base.metadata.sorted_tables)

# Tables with their own natural key. Do not add student data here.
NOT_BASE_ENTITIES = {
    "anonymous_counselor_usage",
    "data_releases",
    "institutions",
    "kb_sources",
    "majors",
    "pathways",
    "pipeline_runs",
}
# Ids from the school catalog and from outside systems, which no table of ours holds.
EXTERNAL_IDS = {
    "cc_id",
    "college_id",
    "connector_id",
    "external_id",
    "major_id",
    "school_id",
    "university_id",
}
# History outlives the row that it describes.
HISTORY_IDS = {"entity_id"}
# Editable tables without history, and why. Student work belongs in `HistoryTracked` instead.
NOT_TRACKED = {
    "application_plans": "due to be replaced by portfolios",
    "application_plan_tasks": "due to be replaced by portfolios",
    "email_codes": "short-lived",
    "refresh_tokens": "short-lived",
}
FIXED_VALUES = re.compile(r"^(status|stage|scope|tier|pathway|plan_tier|preferred_locale|purpose)$")


def _checked_columns(table: Table) -> set[str]:
    return {
        str(check.sqltext).split(" IN ")[0] for check in table.constraints if isinstance(check, CheckConstraint)
    }


def test_every_table_extends_a_base_entity() -> None:
    mapped = {mapper.local_table.name: mapper.class_ for mapper in Base.registry.mappers}
    plain = {name for name, model in mapped.items() if not issubclass(model, AppendOnlyEntity)}
    assert plain == NOT_BASE_ENTITIES
    assert issubclass(mapped["portfolio_steps"], BaseEntity)


def test_every_editable_table_keeps_history_or_says_why_not() -> None:
    editable = [mapper.class_ for mapper in Base.registry.mappers if issubclass(mapper.class_, BaseEntity)]
    untracked = {model.__tablename__ for model in editable if not issubclass(model, HistoryTracked)}
    assert untracked == {name for name in NOT_TRACKED if name in {model.__tablename__ for model in editable}}


@pytest.mark.parametrize("table", TABLES, ids=lambda table: table.name)
def test_ids_have_foreign_keys_with_a_delete_rule(table: Table) -> None:
    for column in table.columns:
        if not column.name.endswith("_id") or column.primary_key or column.name in EXTERNAL_IDS | HISTORY_IDS:
            continue
        rules = [key.ondelete for key in column.foreign_keys]
        assert rules and all(rules), f"{table.name}.{column.name} needs a foreign key with ON DELETE"


@pytest.mark.parametrize("table", TABLES, ids=lambda table: table.name)
def test_fixed_values_have_a_check(table: Table) -> None:
    fixed = {column.name for column in table.columns if FIXED_VALUES.match(column.name)}
    assert fixed <= _checked_columns(table), f"{table.name} needs one_of() in __table_args__"


async def test_database_checks_allow_the_same_values_as_the_models(database_url: str) -> None:
    """`alembic check` does not compare CHECK constraints, so compare them here."""

    def quoted(sql: object) -> set[str]:
        return set(re.findall(r"'([^']*)'", str(sql)))

    def read(connection: Connection) -> dict[str, dict[str, set[str]]]:
        inspector = inspect(connection)
        return {
            table.name: {
                str(check["name"]): quoted(check["sqltext"]) for check in inspector.get_check_constraints(table.name)
            }
            for table in TABLES
        }

    await db.engine.dispose()
    db.configure_engine(database_url)
    await db.init_db()
    async with db.engine.connect() as connection:
        actual = await connection.run_sync(read)
    await db.engine.dispose()
    expected = {
        table.name: {
            str(check.name): quoted(check.sqltext)
            for check in table.constraints
            if isinstance(check, CheckConstraint)
        }
        for table in TABLES
    }
    assert actual == expected
