"""Copy the JSON columns of transfer_plans into tables.

The JSON columns stay for one more release, so that the previous release can still read them.

Revision ID: 0007_transfer_plan_tables
Revises: 0006_token_version
Create Date: 2026-12-29
"""

import json
import logging
import re
from typing import Any
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

logger = logging.getLogger("alembic.runtime.migration")

revision: str = "0007_transfer_plan_tables"
down_revision: str | None = "0006_token_version"
branch_labels = None
depends_on = None

TABLES = ("transfer_plan_schools", "transfer_plan_requirements")
KEY = re.compile(r"[A-Za-z0-9_.-]{1,64}")
STATUSES = ("not_started", "in_progress", "completed")
KINDS = {"major_prep": "course_statuses_json", "cal_getc": "cal_getc_statuses_json"}


def upgrade() -> None:
    schools = _create_table(
        "transfer_plan_schools",
        sa.Column("school_id", sa.String(64), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.UniqueConstraint("plan_id", "school_id", name=op.f("uq_transfer_plan_school")),
    )
    op.create_index(op.f("ix_transfer_plan_schools_school_id"), "transfer_plan_schools", ["school_id"])
    requirements = _create_table(
        "transfer_plan_requirements",
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("requirement_key", sa.String(64), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("grade", sa.String(8), nullable=True),
        sa.UniqueConstraint("plan_id", "kind", "requirement_key", name=op.f("uq_transfer_plan_requirement")),
        sa.CheckConstraint("kind IN ('major_prep', 'cal_getc')", name=op.f("ck_transfer_plan_requirements_kind")),
        sa.CheckConstraint(
            "status IN ('not_started', 'in_progress', 'completed')",
            name=op.f("ck_transfer_plan_requirements_status"),
        ),
    )
    for table in TABLES:
        _create_history_table(f"{table}_history")
    _copy_plans(schools, requirements)


def downgrade() -> None:
    # Every save also writes the JSON columns, so nothing has to be copied back.
    for table in TABLES:
        op.drop_table(f"{table}_history")
        op.drop_table(table)


def _create_table(name: str, *items: Any) -> sa.Table:
    return op.create_table(
        name,
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("plan_id", sa.String(36), nullable=False),
        *items,
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f(f"{name}_pkey")),
        sa.ForeignKeyConstraint(
            ["plan_id"], ["transfer_plans.id"], name=op.f(f"{name}_plan_id_fkey"), ondelete="CASCADE"
        ),
    )


def _create_history_table(name: str) -> None:
    op.create_table(
        name,
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("entity_id", sa.String(36), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("operation", sa.String(16), nullable=False),
        sa.Column("changed_by", sa.String(36), nullable=True),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("profile_id", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f(f"{name}_pkey")),
        sa.UniqueConstraint("entity_id", "version", name=op.f(f"uq_{name}_entity_id")),
        sa.CheckConstraint("operation IN ('update', 'delete')", name=op.f(f"ck_{name}_operation")),
        sa.ForeignKeyConstraint(
            ["profile_id"], ["student_profiles.id"], name=op.f(f"{name}_profile_id_fkey"), ondelete="CASCADE"
        ),
    )
    op.create_index(op.f(f"ix_{name}_profile_id"), name, ["profile_id"])
    op.create_index(op.f(f"ix_{name}_created_at"), name, ["created_at"])


def _copy_plans(schools: sa.Table, requirements: sa.Table) -> None:
    """Copy what the API can read today. Anything else is logged, and stays in its JSON column."""
    bind = op.get_bind()
    plans = bind.execute(
        sa.text(
            "SELECT id, target_school_ids_json, course_statuses_json, cal_getc_statuses_json FROM transfer_plans"
        )
    ).mappings()
    for plan in plans.all():
        school_ids = _load(plan, "target_school_ids_json", list)
        kept = [item for item in dict.fromkeys(filter(_is_key, school_ids))]
        _report_skipped(plan["id"], "target_school_ids_json", len(school_ids) - len(kept))
        if kept:
            bind.execute(
                sa.insert(schools),
                [
                    {"id": str(uuid4()), "plan_id": plan["id"], "school_id": item, "sort_order": index}
                    for index, item in enumerate(kept)
                ],
            )
        for kind, column in KINDS.items():
            statuses = _load(plan, column, dict)
            rows = [
                {"id": str(uuid4()), "plan_id": plan["id"], "kind": kind, "requirement_key": key, **progress}
                for key, item in statuses.items()
                if _is_key(key) and (progress := _progress(item)) is not None
            ]
            _report_skipped(plan["id"], column, len(statuses) - len(rows))
            unknown = sum(_status(item) not in STATUSES for item in statuses.values() if isinstance(item, str | dict))
            if unknown:
                logger.warning(
                    "transfer_plans %s: %s unknown statuses of %s count as not_started", plan["id"], unknown, column
                )
            if rows:
                bind.execute(sa.insert(requirements), rows)


def _load[T: (list[Any], dict[str, Any])](plan: sa.RowMapping, column: str, kind: type[T]) -> T:
    try:
        payload = json.loads(plan[column] or "null")
    except json.JSONDecodeError:
        payload = plan[column]
    if isinstance(payload, kind):
        return payload
    if payload is not None:
        logger.warning("transfer_plans %s: %s is unreadable, so it was not copied", plan["id"], column)
    return kind()


def _is_key(value: object) -> bool:
    return isinstance(value, str) and KEY.fullmatch(value) is not None


def _status(item: str | dict[str, Any]) -> str:
    return str(item.get("status", "not_started")) if isinstance(item, dict) else item


def _progress(item: object) -> dict[str, str | None] | None:
    if not isinstance(item, str | dict):
        return None
    status, grade = _status(item), item.get("grade") if isinstance(item, dict) else None
    if isinstance(grade, str) and (len(grade) > 8 or not grade.isprintable()):
        return None
    return {
        "status": status if status in STATUSES else "not_started",
        "grade": grade if isinstance(grade, str) and grade.strip() else None,
    }


def _report_skipped(plan_id: str, column: str, count: int) -> None:
    if count:
        logger.warning("transfer_plans %s: skipped %s values of %s that cannot be stored", plan_id, count, column)
