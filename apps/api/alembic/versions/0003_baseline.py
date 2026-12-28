"""Create every table, or bring an existing database to the same schema.

Before this revision the API created its tables at startup, and the pipeline and two partial
migrations created some of them too. This revision accepts any of those databases: it creates
what is missing, repairs known differences, and leaves rows alone.

Revision ID: 0003_baseline
Revises: 0002_gold_serving
Create Date: 2026-12-28
"""

import logging

import sqlalchemy as sa
from alembic import op

logger = logging.getLogger("alembic.runtime.migration")

revision: str = "0003_baseline"
down_revision: str | None = "0002_gold_serving"
branch_labels = None
depends_on = None

# A frozen copy of the schema at this revision. Later changes belong in later revisions.
metadata = sa.MetaData()

sa.Table(
    "anonymous_counselor_usage",
    metadata,
    sa.Column("id", sa.String(length=160), primary_key=True),
    sa.Column("queries_used", sa.Integer(), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
)
sa.Table(
    "application_plans",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("profile_id", sa.String(length=36), nullable=False),
    sa.Column("user_id", sa.String(length=36), nullable=True),
    sa.Column("pathway", sa.String(length=32), nullable=False),
    sa.Column("entry_term", sa.String(length=32), nullable=False),
    sa.Column("major_slug", sa.String(length=64), nullable=False),
    sa.Column("target_school_ids_json", sa.Text(), nullable=False),
    sa.Column("cc_id", sa.String(length=64), nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Index("ix_application_plans_profile_id", "profile_id", unique=True),
    sa.Index("ix_application_plans_user_id", "user_id"),
)
sa.Table(
    "data_releases",
    metadata,
    sa.Column("release_id", sa.String(length=36), primary_key=True),
    sa.Column("version_tag", sa.String(length=64), nullable=False),
    sa.Column("status", sa.String(length=32), nullable=False),
    sa.Column("institution_count", sa.Integer(), nullable=False),
    sa.Column("claim_count", sa.Integer(), nullable=False),
    sa.Column("quarantined_count", sa.Integer(), nullable=False),
    sa.Column("quality_report_json", sa.Text(), nullable=False),
    sa.Column("content_hash", sa.String(length=64), nullable=True),
    sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
    sa.Index("ix_data_releases_content_hash", "content_hash"),
    sa.Index("ix_data_releases_status", "status"),
    sa.Index("ix_data_releases_version_tag", "version_tag", unique=True),
)
sa.Table(
    "institutions",
    metadata,
    sa.Column("id", sa.String(length=64), primary_key=True),
    sa.Column("slug", sa.String(length=64), nullable=False),
    sa.Column("kind", sa.String(length=32), nullable=False),
    sa.Column("payload", sa.Text(), nullable=False),
    sa.Index("ix_institutions_kind", "kind"),
    sa.Index("ix_institutions_slug", "slug", unique=True),
)
sa.Table(
    "kb_sources",
    metadata,
    sa.Column("id", sa.String(length=64), primary_key=True),
    sa.Column("name", sa.String(length=256), nullable=False),
    sa.Column("url", sa.String(length=512), nullable=False),
    sa.Column("cycle_year", sa.String(length=32), nullable=False),
    sa.Column("last_fetched_at", sa.String(length=64), nullable=True),
    sa.Column("content_hash", sa.String(length=128), nullable=True),
    sa.Column("diff_status", sa.String(length=32), nullable=False),
    sa.Column("confidence", sa.Float(), nullable=True),
    sa.Column("publish_state", sa.String(length=32), nullable=False),
    sa.Column("payload", sa.Text(), nullable=False),
)
sa.Table(
    "majors",
    metadata,
    sa.Column("id", sa.String(length=64), primary_key=True),
    sa.Column("payload", sa.Text(), nullable=False),
)
sa.Table(
    "pathways",
    metadata,
    sa.Column("id", sa.String(length=128), primary_key=True),
    sa.Column("college_id", sa.String(length=64), nullable=False),
    sa.Column("university_id", sa.String(length=64), nullable=False),
    sa.Column("major_id", sa.String(length=64), nullable=False),
    sa.Column("tag_eligible", sa.Boolean(), nullable=False),
    sa.Column("payload", sa.Text(), nullable=False),
    sa.Index("ix_pathways_college_id", "college_id"),
    sa.Index("ix_pathways_major_id", "major_id"),
    sa.Index("ix_pathways_university_id", "university_id"),
)
sa.Table(
    "pipeline_runs",
    metadata,
    sa.Column("id", sa.String(length=64), primary_key=True),
    sa.Column("started_at", sa.String(length=64), nullable=False),
    sa.Column("finished_at", sa.String(length=64), nullable=True),
    sa.Column("summary", sa.Text(), nullable=False),
)
sa.Table(
    "portfolio_activity_days",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("profile_id", sa.String(length=36), nullable=False),
    sa.Column("activity_date", sa.Date(), nullable=False),
    sa.UniqueConstraint("profile_id", "activity_date", name="uq_portfolio_activity_day"),
    sa.Index("ix_portfolio_activity_days_profile_id", "profile_id"),
)
sa.Table(
    "school_portfolios",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("profile_id", sa.String(length=36), nullable=False),
    sa.Column("user_id", sa.String(length=36), nullable=True),
    sa.Column("name_en", sa.String(length=120), nullable=False),
    sa.Column("name_zh", sa.String(length=120), nullable=False),
    sa.Column("pathway", sa.String(length=32), nullable=False),
    sa.Column("entry_term", sa.String(length=32), nullable=False),
    sa.Column("major_slug", sa.String(length=64), nullable=False),
    sa.Column("cc_id", sa.String(length=64), nullable=True),
    sa.Column("sort_order", sa.Integer(), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Index("ix_school_portfolios_profile_id", "profile_id"),
    sa.Index("ix_school_portfolios_user_id", "user_id"),
)
sa.Table(
    "source_snapshots",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("connector_id", sa.String(length=64), nullable=False),
    sa.Column("external_id", sa.String(length=128), nullable=False),
    sa.Column("source_url", sa.String(length=1024), nullable=False),
    sa.Column("content_sha256", sa.String(length=64), nullable=False),
    sa.Column("http_status", sa.Integer(), nullable=False),
    sa.Column("parser_version", sa.String(length=32), nullable=False),
    sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("raw_payload", sa.Text(), nullable=False),
    sa.UniqueConstraint("connector_id", "external_id", "content_sha256", name="uq_source_snapshots_connector_external_hash"),
    sa.Index("ix_source_snapshots_connector_id", "connector_id"),
    sa.Index("ix_source_snapshots_content_sha256", "content_sha256"),
    sa.Index("ix_source_snapshots_external_id", "external_id"),
)
sa.Table(
    "transfer_plans",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("profile_id", sa.String(length=36), nullable=False),
    sa.Column("user_id", sa.String(length=36), nullable=True),
    sa.Column("cc_id", sa.String(length=64), nullable=False),
    sa.Column("major_slug", sa.String(length=64), nullable=False),
    sa.Column("target_school_ids_json", sa.Text(), nullable=False),
    sa.Column("current_gpa", sa.Float(), nullable=False),
    sa.Column("completed_transferable_units", sa.Float(), nullable=False),
    sa.Column("english_completed_count", sa.Integer(), nullable=False),
    sa.Column("math_completed", sa.Boolean(), nullable=False),
    sa.Column("course_statuses_json", sa.Text(), nullable=False),
    sa.Column("cal_getc_statuses_json", sa.Text(), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Index("ix_transfer_plans_profile_id", "profile_id", unique=True),
    sa.Index("ix_transfer_plans_user_id", "user_id"),
)
sa.Table(
    "users",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("email", sa.String(length=320), nullable=False),
    sa.Column("password_hash", sa.String(length=255), nullable=True),
    sa.Column("google_sub", sa.String(length=255), nullable=True),
    sa.Column("display_name", sa.String(length=120), nullable=True),
    sa.Column("preferred_locale", sa.String(length=16), nullable=False),
    sa.Column("plan_tier", sa.String(length=32), nullable=False),
    sa.Column("counselor_queries_used", sa.Integer(), nullable=False),
    sa.Column("is_active", sa.Boolean(), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Index("ix_users_email", "email", unique=True),
    sa.Index("ix_users_google_sub", "google_sub", unique=True),
)
sa.Table(
    "application_plan_tasks",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("plan_id", sa.String(length=36), sa.ForeignKey("application_plans.id", ondelete="CASCADE"), nullable=False),
    sa.Column("school_id", sa.String(length=64), nullable=True),
    sa.Column("template_key", sa.String(length=80), nullable=True),
    sa.Column("title_en", sa.String(length=240), nullable=False),
    sa.Column("title_zh", sa.String(length=240), nullable=False),
    sa.Column("description_en", sa.Text(), nullable=False),
    sa.Column("description_zh", sa.Text(), nullable=False),
    sa.Column("status", sa.String(length=24), nullable=False),
    sa.Column("due_date", sa.Date(), nullable=True),
    sa.Column("notes", sa.Text(), nullable=False),
    sa.Column("citation_json", sa.Text(), nullable=True),
    sa.Column("sort_order", sa.Integer(), nullable=False),
    sa.Column("is_custom", sa.Boolean(), nullable=False),
    sa.Column("estimated_hours", sa.Float(), nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Index("ix_application_plan_tasks_plan_id", "plan_id"),
    sa.Index("ix_application_plan_tasks_school_id", "school_id"),
)
sa.Table(
    "canonical_admissions_cycles",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("release_id", sa.String(length=36), sa.ForeignKey("data_releases.release_id"), nullable=False),
    sa.Column("institution_slug", sa.String(length=64), nullable=False),
    sa.Column("cycle", sa.String(length=16), nullable=False),
    sa.Column("payload_json", sa.Text(), nullable=False),
    sa.UniqueConstraint("release_id", "institution_slug", "cycle", name="uq_canonical_admissions_cycle"),
    sa.Index("ix_canonical_admissions_cycles_institution_slug", "institution_slug"),
    sa.Index("ix_canonical_admissions_cycles_release_id", "release_id"),
)
sa.Table(
    "canonical_deadlines",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("release_id", sa.String(length=36), sa.ForeignKey("data_releases.release_id"), nullable=False),
    sa.Column("institution_slug", sa.String(length=64), nullable=False),
    sa.Column("cycle", sa.String(length=16), nullable=False),
    sa.Column("plan", sa.String(length=32), nullable=False),
    sa.Column("deadline_date", sa.String(length=16), nullable=False),
    sa.Column("source_url", sa.String(length=1024), nullable=False),
    sa.Column("payload_json", sa.Text(), nullable=False),
    sa.Index("ix_canonical_deadlines_institution_slug", "institution_slug"),
    sa.Index("ix_canonical_deadlines_release_id", "release_id"),
)
sa.Table(
    "canonical_essay_prompts",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("release_id", sa.String(length=36), sa.ForeignKey("data_releases.release_id"), nullable=False),
    sa.Column("institution_slug", sa.String(length=64), nullable=False),
    sa.Column("cycle", sa.String(length=16), nullable=False),
    sa.Column("payload_json", sa.Text(), nullable=False),
    sa.Index("ix_canonical_essay_prompts_institution_slug", "institution_slug"),
    sa.Index("ix_canonical_essay_prompts_release_id", "release_id"),
)
sa.Table(
    "canonical_institutions",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("release_id", sa.String(length=36), sa.ForeignKey("data_releases.release_id"), nullable=False),
    sa.Column("slug", sa.String(length=64), nullable=False),
    sa.Column("ipeds_unitid", sa.Integer(), nullable=True),
    sa.Column("payload_json", sa.Text(), nullable=False),
    sa.UniqueConstraint("release_id", "slug", name="uq_canonical_institutions_release_slug"),
    sa.Index("ix_canonical_institutions_release_id", "release_id"),
    sa.Index("ix_canonical_institutions_slug", "slug"),
)
sa.Table(
    "canonical_transfer_agreements",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("release_id", sa.String(length=36), sa.ForeignKey("data_releases.release_id"), nullable=False),
    sa.Column("institution_slug", sa.String(length=64), nullable=False),
    sa.Column("payload_json", sa.Text(), nullable=False),
    sa.Index("ix_canonical_transfer_agreements_institution_slug", "institution_slug"),
    sa.Index("ix_canonical_transfer_agreements_release_id", "release_id"),
)
sa.Table(
    "institution_claims",
    metadata,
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
    sa.Column("verified_at", sa.String(length=32), nullable=True),
    sa.Column("quarantined", sa.Boolean(), nullable=False),
    sa.Column("quarantine_reason", sa.Text(), nullable=True),
    sa.UniqueConstraint("snapshot_id", "institution_slug", "domain", "field_key", name="uq_institution_claims_snapshot_field"),
    sa.Index("ix_institution_claims_domain", "domain"),
    sa.Index("ix_institution_claims_field_key", "field_key"),
    sa.Index("ix_institution_claims_institution_slug", "institution_slug"),
    sa.Index("ix_institution_claims_ipeds_unitid", "ipeds_unitid"),
    sa.Index("ix_institution_claims_snapshot_id", "snapshot_id"),
    sa.Index("ix_institution_claims_source_tier", "source_tier"),
)
sa.Table(
    "portfolio_schools",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("school_portfolios.id", ondelete="CASCADE"), nullable=False),
    sa.Column("school_id", sa.String(length=64), nullable=False),
    sa.Column("tier", sa.String(length=16), nullable=False),
    sa.Column("sort_order", sa.Integer(), nullable=False),
    sa.UniqueConstraint("portfolio_id", "school_id", name="uq_portfolio_school"),
    sa.Index("ix_portfolio_schools_portfolio_id", "portfolio_id"),
    sa.Index("ix_portfolio_schools_school_id", "school_id"),
)
sa.Table(
    "portfolio_steps",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("school_portfolios.id", ondelete="CASCADE"), nullable=False),
    sa.Column("school_id", sa.String(length=64), nullable=True),
    sa.Column("template_key", sa.String(length=80), nullable=True),
    sa.Column("stage", sa.String(length=24), nullable=False),
    sa.Column("scope", sa.String(length=24), nullable=False),
    sa.Column("title_en", sa.String(length=240), nullable=False),
    sa.Column("title_zh", sa.String(length=240), nullable=False),
    sa.Column("tip_en", sa.Text(), nullable=False),
    sa.Column("tip_zh", sa.Text(), nullable=False),
    sa.Column("status", sa.String(length=24), nullable=False),
    sa.Column("due_date", sa.Date(), nullable=True),
    sa.Column("minutes", sa.Integer(), nullable=False),
    sa.Column("sort_order", sa.Integer(), nullable=False),
    sa.Column("is_custom", sa.Boolean(), nullable=False),
    sa.Column("source_label", sa.String(length=180), nullable=True),
    sa.Column("source_url", sa.Text(), nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Index("ix_portfolio_steps_portfolio_id", "portfolio_id"),
    sa.Index("ix_portfolio_steps_school_id", "school_id"),
)
sa.Table(
    "refresh_tokens",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id"), nullable=False),
    sa.Column("token_hash", sa.String(length=64), nullable=False),
    sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Index("ix_refresh_tokens_token_hash", "token_hash", unique=True),
    sa.Index("ix_refresh_tokens_user_id", "user_id"),
)
sa.Table(
    "student_profiles",
    metadata,
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id"), nullable=True),
    sa.Column("payload", sa.Text(), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Index("ix_student_profiles_user_id", "user_id"),
)


def upgrade() -> None:
    bind = op.get_bind()
    existing = set(sa.inspect(bind).get_table_names())
    metadata.create_all(bind)
    for table in metadata.sorted_tables:
        if table.name in existing:
            _add_missing_columns(bind, table)
            _repair_column_types(bind, table)
            _repair_indexes(bind, table)
            _repair_constraints(bind, table)


def downgrade() -> None:
    raise NotImplementedError("The baseline cannot be reversed, because that would drop every table.")


def _add_missing_columns(bind: sa.Connection, table: sa.Table) -> None:
    present = {column["name"] for column in sa.inspect(bind).get_columns(table.name)}
    for column in table.columns:
        if column.name in present:
            continue
        if not column.nullable:
            # No release ever added a required column to an existing table, so this is not our schema.
            raise RuntimeError(f"{table.name} has no {column.name} column, and it cannot be filled in.")
        op.add_column(table.name, sa.Column(column.name, column.type, nullable=True))


def _repair_column_types(bind: sa.Connection, table: sa.Table) -> None:
    present = {column["name"]: column for column in sa.inspect(bind).get_columns(table.name)}
    if table.name == "users" and not present["password_hash"]["nullable"]:
        with op.batch_alter_table("users") as batch:
            batch.alter_column("password_hash", existing_type=sa.String(length=255), nullable=True)
    if bind.dialect.name != "postgresql":
        return
    # Early pipeline versions stored these as INTEGER and TEXT, which the API cannot write to.
    for column in table.columns:
        if column.name not in present:
            continue
        found = present[column.name]["type"]
        if isinstance(column.type, sa.Boolean) and isinstance(found, sa.Integer):
            op.alter_column(table.name, column.name, type_=column.type, postgresql_using=f"{column.name} <> 0")
        elif isinstance(column.type, sa.DateTime) and isinstance(found, sa.Text):
            op.alter_column(table.name, column.name, type_=column.type, postgresql_using=f"{column.name}::timestamptz")


def _repair_indexes(bind: sa.Connection, table: sa.Table) -> None:
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns(table.name)}
    present = {index["name"]: bool(index["unique"]) for index in inspector.get_indexes(table.name)}
    for index in table.indexes:
        if not columns.issuperset(column.name for column in index.columns):
            continue
        if present.get(index.name) == index.unique:
            continue
        if index.name in present:
            op.drop_index(index.name, table_name=table.name)
        index.create(bind)


def _repair_constraints(bind: sa.Connection, table: sa.Table) -> None:
    inspector = sa.inspect(bind)
    present = {tuple(item["column_names"]): item["name"] for item in inspector.get_unique_constraints(table.name)}
    expected = {
        tuple(column.name for column in constraint.columns): constraint.name
        for constraint in table.constraints
        if isinstance(constraint, sa.UniqueConstraint)
    }
    for columns, name in expected.items():
        if columns not in present:
            with op.batch_alter_table(table.name) as batch:
                batch.create_unique_constraint(name, list(columns))
        elif present[columns] != name and bind.dialect.name == "postgresql":
            op.execute(f'ALTER TABLE {table.name} RENAME CONSTRAINT "{present[columns]}" TO {name}')
    if bind.dialect.name != "postgresql":
        return
    for columns, name in present.items():
        if columns not in expected:
            logger.info("Dropping unique constraint %s: an index or a renamed constraint replaces it.", name)
            op.drop_constraint(name, table.name, type_="unique")
    linked = {column for key in inspector.get_foreign_keys(table.name) for column in key["constrained_columns"]}
    for key in table.foreign_keys:
        if key.parent.name not in linked:
            op.create_foreign_key(
                None, table.name, key.column.table.name, [key.parent.name], [key.column.name], ondelete=key.ondelete
            )
