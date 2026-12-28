"""Superseded by 0003_baseline, which creates every table.

Kept empty so that a database already stamped with this revision can still upgrade.

Revision ID: 0001_data_platform
Revises:
Create Date: 2026-12-20
"""

revision: str = "0001_data_platform"
down_revision: str | None = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
