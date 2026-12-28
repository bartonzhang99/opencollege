"""Normalize plan and transfer JSON collections into child tables.

Revision ID: 0003_normalize_plan_collections
Revises: 0002_gold_serving
Create Date: 2026-12-28
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

from src.schema_migrate import normalize_legacy_plan_collections, restore_legacy_plan_collections

revision: str = "0003_normalize_plan_collections"
down_revision: Union[str, None] = "0002_gold_serving"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = set(inspector.get_table_names())
    if "application_plans" in tables and "application_plan_schools" not in tables:
        op.create_table(
            "application_plan_schools",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("plan_id", sa.String(length=36), sa.ForeignKey("application_plans.id", ondelete="CASCADE"), nullable=False),
            sa.Column("school_id", sa.String(length=64), nullable=False),
            sa.Column("sort_order", sa.Integer(), nullable=False),
            sa.UniqueConstraint("plan_id", "school_id", name="uq_application_plan_school"),
        )
        op.create_index("ix_application_plan_schools_school_id", "application_plan_schools", ["school_id"])
    if "transfer_plans" in tables and "transfer_plan_schools" not in tables:
        op.create_table(
            "transfer_plan_schools",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("plan_id", sa.String(length=36), sa.ForeignKey("transfer_plans.id", ondelete="CASCADE"), nullable=False),
            sa.Column("school_id", sa.String(length=64), nullable=False),
            sa.Column("sort_order", sa.Integer(), nullable=False),
            sa.UniqueConstraint("plan_id", "school_id", name="uq_transfer_plan_school"),
        )
        op.create_index("ix_transfer_plan_schools_school_id", "transfer_plan_schools", ["school_id"])
    if "transfer_plans" in tables and "transfer_course_progress" not in tables:
        op.create_table(
            "transfer_course_progress",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("plan_id", sa.String(length=36), sa.ForeignKey("transfer_plans.id", ondelete="CASCADE"), nullable=False),
            sa.Column("requirement_id", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False),
            sa.Column("grade", sa.String(length=8), nullable=True),
            sa.UniqueConstraint("plan_id", "requirement_id", name="uq_transfer_course_progress"),
        )
        op.create_index("ix_transfer_course_progress_requirement_id", "transfer_course_progress", ["requirement_id"])
    if "transfer_plans" in tables and "transfer_cal_getc_progress" not in tables:
        op.create_table(
            "transfer_cal_getc_progress",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("plan_id", sa.String(length=36), sa.ForeignKey("transfer_plans.id", ondelete="CASCADE"), nullable=False),
            sa.Column("area_id", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False),
            sa.Column("grade", sa.String(length=8), nullable=True),
            sa.UniqueConstraint("plan_id", "area_id", name="uq_transfer_cal_getc_progress"),
        )
        op.create_index("ix_transfer_cal_getc_progress_area_id", "transfer_cal_getc_progress", ["area_id"])
    normalize_legacy_plan_collections(bind)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = set(inspector.get_table_names())
    if "application_plans" in tables:
        columns = {column["name"] for column in inspector.get_columns("application_plans")}
        if "target_school_ids_json" not in columns:
            op.add_column(
                "application_plans",
                sa.Column("target_school_ids_json", sa.Text(), nullable=False, server_default="[]"),
            )
    if "application_plan_tasks" in tables:
        columns = {column["name"] for column in inspector.get_columns("application_plan_tasks")}
        if "citation_json" not in columns:
            op.add_column("application_plan_tasks", sa.Column("citation_json", sa.Text(), nullable=True))
    if "transfer_plans" in tables:
        columns = {column["name"] for column in inspector.get_columns("transfer_plans")}
        if "target_school_ids_json" not in columns:
            op.add_column(
                "transfer_plans",
                sa.Column("target_school_ids_json", sa.Text(), nullable=False, server_default="[]"),
            )
        if "course_statuses_json" not in columns:
            op.add_column(
                "transfer_plans",
                sa.Column("course_statuses_json", sa.Text(), nullable=False, server_default="{}"),
            )
        if "cal_getc_statuses_json" not in columns:
            op.add_column(
                "transfer_plans",
                sa.Column("cal_getc_statuses_json", sa.Text(), nullable=False, server_default="{}"),
            )
    inspector.clear_cache()
    restore_legacy_plan_collections(bind)
    tables = set(inspect(bind).get_table_names())
    for table in (
        "transfer_cal_getc_progress",
        "transfer_course_progress",
        "transfer_plan_schools",
        "application_plan_schools",
    ):
        if table in tables:
            op.drop_table(table)
    if "application_plan_tasks" in tables:
        columns = {column["name"] for column in inspect(bind).get_columns("application_plan_tasks")}
        for column in (
            "citation_snippet",
            "citation_last_verified",
            "citation_cycle_year",
            "citation_source_url",
            "citation_source_name",
        ):
            if column in columns:
                op.drop_column("application_plan_tasks", column)
