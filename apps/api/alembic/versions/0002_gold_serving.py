"""Add Gold content hash and claim freshness columns.

Revision ID: 0002_gold_serving
Revises: 0001_data_platform
Create Date: 2026-12-20
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_gold_serving"
down_revision: Union[str, None] = "0001_data_platform"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("data_releases", sa.Column("content_hash", sa.String(length=64), nullable=True))
    op.create_index("ix_data_releases_content_hash", "data_releases", ["content_hash"])
    op.add_column("institution_claims", sa.Column("verified_at", sa.String(length=32), nullable=True))
    op.create_unique_constraint(
        "uq_institution_claims_snapshot_field",
        "institution_claims",
        ["snapshot_id", "institution_slug", "domain", "field_key"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_institution_claims_snapshot_field", "institution_claims", type_="unique")
    op.drop_column("institution_claims", "verified_at")
    op.drop_index("ix_data_releases_content_hash", table_name="data_releases")
    op.drop_column("data_releases", "content_hash")
