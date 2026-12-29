"""Add a token version to accounts, so that access tokens can be cancelled.

Revision ID: 0006_token_version
Revises: 0005_history
Create Date: 2026-12-29
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0006_token_version"
down_revision: str | None = "0005_history"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("token_version", sa.Integer(), server_default="0", nullable=False))


def downgrade() -> None:
    op.drop_column("users", "token_version")
