"""Add codes sent by email, and record when an account's email was confirmed.

Revision ID: 0007_email_codes
Revises: 0006_token_version
Create Date: 2026-12-29
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0007_email_codes"
down_revision: str | None = "0006_token_version"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True))
    # Google confirmed the email of an account that has no password.
    op.execute(
        "UPDATE users SET email_verified_at = created_at WHERE google_sub IS NOT NULL AND password_hash IS NULL"
    )
    op.create_table(
        "email_codes",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("purpose IN ('verify_email', 'reset_password')", name=op.f("ck_email_codes_purpose")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("email_codes_user_id_fkey"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("email_codes_pkey")),
    )
    op.create_index(op.f("ix_email_codes_user_id"), "email_codes", ["user_id"])


def downgrade() -> None:
    op.drop_table("email_codes")
    op.drop_column("users", "email_verified_at")
