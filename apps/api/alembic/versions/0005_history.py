"""Add history tables for student work.

Revision ID: 0005_history
Revises: 0004_base_entity
Create Date: 2026-12-28
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0005_history"
down_revision: str | None = "0004_base_entity"
branch_labels = None
depends_on = None

# tracked table, owner column, owner table
TRACKED = [
    ("portfolio_schools", "profile_id", "student_profiles"),
    ("portfolio_steps", "profile_id", "student_profiles"),
    ("school_portfolios", "profile_id", "student_profiles"),
    ("student_profiles", "profile_id", "student_profiles"),
    ("transfer_plans", "profile_id", "student_profiles"),
    ("users", "user_id", "users"),
]


def upgrade() -> None:
    for tracked, owner_column, owner_table in TRACKED:
        table = f"{tracked}_history"
        op.create_table(
            table,
            sa.Column("id", sa.String(36), nullable=False),
            sa.Column("entity_id", sa.String(36), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("operation", sa.String(16), nullable=False),
            sa.Column("changed_by", sa.String(36), nullable=True),
            sa.Column("snapshot", sa.JSON(), nullable=False),
            sa.Column(owner_column, sa.String(36), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.PrimaryKeyConstraint("id", name=op.f(f"{table}_pkey")),
            sa.UniqueConstraint("entity_id", "version", name=op.f(f"uq_{table}_entity_id")),
            sa.CheckConstraint("operation IN ('update', 'delete')", name=op.f(f"ck_{table}_operation")),
            sa.ForeignKeyConstraint(
                [owner_column],
                [f"{owner_table}.id"],
                name=op.f(f"{table}_{owner_column}_fkey"),
                ondelete="CASCADE",
            ),
        )
        op.create_index(op.f(f"ix_{table}_{owner_column}"), table, [owner_column])
        op.create_index(op.f(f"ix_{table}_created_at"), table, ["created_at"])


def downgrade() -> None:
    for tracked, *_ in TRACKED:
        op.drop_table(f"{tracked}_history")
