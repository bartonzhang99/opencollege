"""Add missing timestamps, foreign keys, value checks and unique keys.

Revision ID: 0004_base_entity
Revises: 0003_baseline
Create Date: 2026-12-28
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0004_base_entity"
down_revision: str | None = "0003_baseline"
branch_labels = None
depends_on = None

# SQLite does not store names for these keys, so tell Alembic what to call them.
NAMING = {"fk": "%(table_name)s_%(column_0_name)s_fkey"}

NEW_TIMESTAMPS = {
    "canonical_admissions_cycles": ["created_at"],
    "canonical_deadlines": ["created_at"],
    "canonical_essay_prompts": ["created_at"],
    "canonical_institutions": ["created_at"],
    "canonical_transfer_agreements": ["created_at"],
    "institution_claims": ["created_at"],
    "portfolio_activity_days": ["created_at"],
    "portfolio_schools": ["created_at", "updated_at"],
    "source_snapshots": ["created_at"],
    "transfer_plans": ["created_at"],
}
EXISTING_TIMESTAMPS = {
    "application_plan_tasks": ["created_at", "updated_at"],
    "application_plans": ["created_at", "updated_at"],
    "portfolio_steps": ["created_at", "updated_at"],
    "refresh_tokens": ["created_at"],
    "school_portfolios": ["created_at", "updated_at"],
    "student_profiles": ["created_at", "updated_at"],
    "transfer_plans": ["updated_at"],
    "users": ["created_at", "updated_at"],
}
# table, column, referenced table, referenced column, ON DELETE
NEW_FOREIGN_KEYS = [
    ("application_plans", "profile_id", "student_profiles", "id", "CASCADE"),
    ("application_plans", "user_id", "users", "id", "CASCADE"),
    ("portfolio_activity_days", "profile_id", "student_profiles", "id", "CASCADE"),
    ("school_portfolios", "profile_id", "student_profiles", "id", "CASCADE"),
    ("school_portfolios", "user_id", "users", "id", "CASCADE"),
    ("transfer_plans", "profile_id", "student_profiles", "id", "CASCADE"),
    ("transfer_plans", "user_id", "users", "id", "CASCADE"),
]
# These existed without an ON DELETE rule.
CHANGED_FOREIGN_KEYS = [
    ("canonical_admissions_cycles", "release_id", "data_releases", "release_id", "CASCADE"),
    ("canonical_deadlines", "release_id", "data_releases", "release_id", "CASCADE"),
    ("canonical_essay_prompts", "release_id", "data_releases", "release_id", "CASCADE"),
    ("canonical_institutions", "release_id", "data_releases", "release_id", "CASCADE"),
    ("canonical_transfer_agreements", "release_id", "data_releases", "release_id", "CASCADE"),
    ("institution_claims", "snapshot_id", "source_snapshots", "id", "RESTRICT"),
    ("refresh_tokens", "user_id", "users", "id", "CASCADE"),
    ("student_profiles", "user_id", "users", "id", "CASCADE"),
]
CHECKS = {
    "application_plan_tasks": {"status": ("todo", "in_progress", "done")},
    "application_plans": {"pathway": ("direct_undergrad", "ca_cc_transfer")},
    "data_releases": {"status": ("building", "published", "failed")},
    "portfolio_schools": {"tier": ("reach", "match", "safety")},
    "portfolio_steps": {
        "scope": ("shared", "school", "submission"),
        "stage": ("academics", "materials", "specifics", "submit"),
        "status": ("todo", "in_progress", "done"),
    },
    "school_portfolios": {"pathway": ("direct_undergrad", "ca_cc_transfer")},
    "users": {"plan_tier": ("free", "pro_monthly", "cycle_pass"), "preferred_locale": ("en", "zh-Hans")},
}
UNIQUE_KEYS = {
    "application_plan_tasks": ("uq_application_plan_tasks_template", ["plan_id", "template_key"]),
    "portfolio_steps": ("uq_portfolio_steps_template", ["portfolio_id", "template_key"]),
}


def _tables() -> list[str]:
    keys = {row[0] for row in NEW_FOREIGN_KEYS + CHANGED_FOREIGN_KEYS}
    return sorted(keys | set(NEW_TIMESTAMPS) | set(EXISTING_TIMESTAMPS) | set(CHECKS) | set(UNIQUE_KEYS))


def _keys_of(table: str, rows: list[tuple[str, str, str, str, str]]) -> list[tuple[str, str, str, str]]:
    return [row[1:] for row in rows if row[0] == table]


def _reject_rows_that_break_a_rule() -> None:
    """Name every problem at once, before changing anything."""
    queries = {}
    for table, column, target, target_column, _ in NEW_FOREIGN_KEYS + CHANGED_FOREIGN_KEYS:
        queries[f"{table}.{column} has no match in {target}"] = (
            f"SELECT count(*) FROM {table} WHERE {column} IS NOT NULL"
            f" AND NOT EXISTS (SELECT 1 FROM {target} WHERE {target}.{target_column} = {table}.{column})"
        )
    for table, checks in CHECKS.items():
        for column, values in checks.items():
            allowed = ", ".join(f"'{value}'" for value in values)
            queries[f"{table}.{column} is not one of {allowed}"] = (
                f"SELECT count(*) FROM {table} WHERE {column} NOT IN ({allowed})"
            )
    for table, (_, columns) in UNIQUE_KEYS.items():
        names = ", ".join(columns)
        present = " AND ".join(f"{column} IS NOT NULL" for column in columns)
        queries[f"{table} repeats ({names})"] = (
            f"SELECT count(*) FROM (SELECT 1 FROM {table} WHERE {present}"
            f" GROUP BY {names} HAVING count(*) > 1) AS repeated"
        )
    counts = {problem: op.get_bind().execute(sa.text(query)).scalar_one() for problem, query in queries.items()}
    problems = [f"{problem}: {count}" for problem, count in counts.items() if count]
    if problems:
        raise RuntimeError("Fix or delete these rows, then start the API again. " + "; ".join(problems))


def upgrade() -> None:
    _reject_rows_that_break_a_rule()
    timestamp = sa.DateTime(timezone=True)
    for table in _tables():
        keys = sa.inspect(op.get_bind()).get_foreign_keys(table)
        linked = {column for key in keys for column in key["constrained_columns"]}
        with op.batch_alter_table(table, naming_convention=NAMING) as batch:
            for column in NEW_TIMESTAMPS.get(table, []):
                batch.add_column(sa.Column(column, timestamp, nullable=False, server_default=sa.func.now()))
            for column in EXISTING_TIMESTAMPS.get(table, []):
                batch.alter_column(column, existing_type=timestamp, server_default=sa.func.now())
            for column, *_ in _keys_of(table, CHANGED_FOREIGN_KEYS):
                # The baseline could not add this key to SQLite tables that never had it.
                if column in linked:
                    batch.drop_constraint(f"{table}_{column}_fkey", type_="foreignkey")
            for column, target, target_column, on_delete in _keys_of(table, NEW_FOREIGN_KEYS + CHANGED_FOREIGN_KEYS):
                batch.create_foreign_key(
                    f"{table}_{column}_fkey", target, [column], [target_column], ondelete=on_delete
                )
            for column, values in CHECKS.get(table, {}).items():
                allowed = ", ".join(f"'{value}'" for value in values)
                batch.create_check_constraint(op.f(f"ck_{table}_{column}"), f"{column} IN ({allowed})")
            if table in UNIQUE_KEYS:
                batch.create_unique_constraint(*UNIQUE_KEYS[table])


def downgrade() -> None:
    for table in _tables():
        with op.batch_alter_table(table, naming_convention=NAMING) as batch:
            if table in UNIQUE_KEYS:
                batch.drop_constraint(UNIQUE_KEYS[table][0], type_="unique")
            for column in CHECKS.get(table, {}):
                batch.drop_constraint(op.f(f"ck_{table}_{column}"), type_="check")
            for column, *_ in _keys_of(table, NEW_FOREIGN_KEYS + CHANGED_FOREIGN_KEYS):
                batch.drop_constraint(f"{table}_{column}_fkey", type_="foreignkey")
            for column, target, target_column, _ in _keys_of(table, CHANGED_FOREIGN_KEYS):
                batch.create_foreign_key(f"{table}_{column}_fkey", target, [column], [target_column])
            for column in EXISTING_TIMESTAMPS.get(table, []):
                batch.alter_column(column, existing_type=sa.DateTime(timezone=True), server_default=None)
            for column in NEW_TIMESTAMPS.get(table, []):
                batch.drop_column(column)
