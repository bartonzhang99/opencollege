"""Superseded by 0003_baseline, which creates every table.

Kept empty so that a database already stamped with this revision can still upgrade.

Revision ID: 0002_gold_serving
Revises: 0001_data_platform
Create Date: 2026-12-20
"""

revision: str = "0002_gold_serving"
down_revision: str | None = "0001_data_platform"
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
