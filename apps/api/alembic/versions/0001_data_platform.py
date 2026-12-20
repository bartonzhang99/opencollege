"""Add Bronze, Silver, and Gold data platform tables.

Revision ID: 0001_data_platform
Revises:
Create Date: 2026-12-20
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_data_platform"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "source_snapshots",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("connector_id", sa.String(length=64), nullable=False),
        sa.Column("external_id", sa.String(length=128), nullable=False),
        sa.Column("source_url", sa.String(length=1024), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("http_status", sa.Integer(), nullable=False),
        sa.Column("parser_version", sa.String(length=32), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("raw_payload", sa.Text(), nullable=False),
        sa.UniqueConstraint(
            "connector_id",
            "external_id",
            "content_sha256",
            name="uq_source_snapshots_connector_external_hash",
        ),
    )
    op.create_index("ix_source_snapshots_connector_id", "source_snapshots", ["connector_id"])
    op.create_index("ix_source_snapshots_external_id", "source_snapshots", ["external_id"])
    op.create_index("ix_source_snapshots_content_sha256", "source_snapshots", ["content_sha256"])

    op.create_table(
        "institution_claims",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("snapshot_id", sa.String(length=36), sa.ForeignKey("source_snapshots.id"), nullable=False),
        sa.Column("institution_slug", sa.String(length=64), nullable=False),
        sa.Column("ipeds_unitid", sa.Integer(), nullable=True),
        sa.Column("cycle_year", sa.String(length=32), nullable=True),
        sa.Column("domain", sa.String(length=64), nullable=False),
        sa.Column("field_key", sa.String(length=128), nullable=False),
        sa.Column("value_json", sa.Text(), nullable=False),
        sa.Column("source_tier", sa.String(length=32), nullable=False),
        sa.Column("source_url", sa.String(length=1024), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verified_by", sa.String(length=128), nullable=True),
        sa.Column("quarantined", sa.Boolean(), nullable=False),
        sa.Column("quarantine_reason", sa.Text(), nullable=True),
    )
    op.create_index("ix_institution_claims_snapshot_id", "institution_claims", ["snapshot_id"])
    op.create_index("ix_institution_claims_institution_slug", "institution_claims", ["institution_slug"])
    op.create_index("ix_institution_claims_ipeds_unitid", "institution_claims", ["ipeds_unitid"])
    op.create_index("ix_institution_claims_domain", "institution_claims", ["domain"])
    op.create_index("ix_institution_claims_field_key", "institution_claims", ["field_key"])
    op.create_index("ix_institution_claims_source_tier", "institution_claims", ["source_tier"])

    op.create_table(
        "data_releases",
        sa.Column("release_id", sa.String(length=36), primary_key=True),
        sa.Column("version_tag", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("institution_count", sa.Integer(), nullable=False),
        sa.Column("claim_count", sa.Integer(), nullable=False),
        sa.Column("quarantined_count", sa.Integer(), nullable=False),
        sa.Column("quality_report_json", sa.Text(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("version_tag"),
    )
    op.create_index("ix_data_releases_version_tag", "data_releases", ["version_tag"])
    op.create_index("ix_data_releases_status", "data_releases", ["status"])

    op.create_table(
        "canonical_institutions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("release_id", sa.String(length=36), sa.ForeignKey("data_releases.release_id"), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("ipeds_unitid", sa.Integer(), nullable=True),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.UniqueConstraint("release_id", "slug", name="uq_canonical_institutions_release_slug"),
    )
    op.create_table(
        "canonical_admissions_cycles",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("release_id", sa.String(length=36), sa.ForeignKey("data_releases.release_id"), nullable=False),
        sa.Column("institution_slug", sa.String(length=64), nullable=False),
        sa.Column("cycle", sa.String(length=16), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.UniqueConstraint("release_id", "institution_slug", "cycle", name="uq_canonical_admissions_cycle"),
    )
    op.create_table(
        "canonical_deadlines",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("release_id", sa.String(length=36), sa.ForeignKey("data_releases.release_id"), nullable=False),
        sa.Column("institution_slug", sa.String(length=64), nullable=False),
        sa.Column("cycle", sa.String(length=16), nullable=False),
        sa.Column("plan", sa.String(length=32), nullable=False),
        sa.Column("deadline_date", sa.String(length=16), nullable=False),
        sa.Column("source_url", sa.String(length=1024), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
    )
    op.create_table(
        "canonical_transfer_agreements",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("release_id", sa.String(length=36), sa.ForeignKey("data_releases.release_id"), nullable=False),
        sa.Column("institution_slug", sa.String(length=64), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
    )
    op.create_table(
        "canonical_essay_prompts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("release_id", sa.String(length=36), sa.ForeignKey("data_releases.release_id"), nullable=False),
        sa.Column("institution_slug", sa.String(length=64), nullable=False),
        sa.Column("cycle", sa.String(length=16), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("canonical_essay_prompts")
    op.drop_table("canonical_transfer_agreements")
    op.drop_table("canonical_deadlines")
    op.drop_table("canonical_admissions_cycles")
    op.drop_table("canonical_institutions")
    op.drop_table("data_releases")
    op.drop_table("institution_claims")
    op.drop_table("source_snapshots")
