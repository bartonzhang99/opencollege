from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.db import Base
from src.models.ids import new_uuid, utcnow


class SourceSnapshot(Base):
    __tablename__ = "source_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "connector_id",
            "external_id",
            "content_sha256",
            name="uq_source_snapshots_connector_external_hash",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    connector_id: Mapped[str] = mapped_column(String(64), index=True)
    external_id: Mapped[str] = mapped_column(String(128), index=True)
    source_url: Mapped[str] = mapped_column(String(1024))
    content_sha256: Mapped[str] = mapped_column(String(64), index=True)
    http_status: Mapped[int] = mapped_column(Integer)
    parser_version: Mapped[str] = mapped_column(String(32))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    raw_payload: Mapped[str] = mapped_column(Text)


class InstitutionClaim(Base):
    __tablename__ = "institution_claims"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    snapshot_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_snapshots.id"), index=True)
    institution_slug: Mapped[str] = mapped_column(String(64), index=True)
    ipeds_unitid: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    cycle_year: Mapped[str | None] = mapped_column(String(32), nullable=True)
    domain: Mapped[str] = mapped_column(String(64), index=True)
    field_key: Mapped[str] = mapped_column(String(128), index=True)
    value_json: Mapped[str] = mapped_column(Text)
    source_tier: Mapped[str] = mapped_column(String(32), index=True)
    source_url: Mapped[str] = mapped_column(String(1024))
    confidence: Mapped[float] = mapped_column(Float)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    verified_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    verified_at: Mapped[str | None] = mapped_column(String(32), nullable=True)
    quarantined: Mapped[bool] = mapped_column(Boolean, default=False)
    quarantine_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    __table_args__ = (
        UniqueConstraint(
            "snapshot_id",
            "institution_slug",
            "domain",
            "field_key",
            name="uq_institution_claims_snapshot_field",
        ),
    )


class DataRelease(Base):
    __tablename__ = "data_releases"

    release_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    version_tag: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(32), index=True)
    institution_count: Mapped[int] = mapped_column(Integer, default=0)
    claim_count: Mapped[int] = mapped_column(Integer, default=0)
    quarantined_count: Mapped[int] = mapped_column(Integer, default=0)
    quality_report_json: Mapped[str] = mapped_column(Text, default="{}")
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CanonicalInstitution(Base):
    __tablename__ = "canonical_institutions"
    __table_args__ = (UniqueConstraint("release_id", "slug", name="uq_canonical_institutions_release_slug"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    release_id: Mapped[str] = mapped_column(String(36), ForeignKey("data_releases.release_id"), index=True)
    slug: Mapped[str] = mapped_column(String(64), index=True)
    ipeds_unitid: Mapped[int | None] = mapped_column(Integer, nullable=True)
    payload_json: Mapped[str] = mapped_column(Text)


class CanonicalAdmissionsCycle(Base):
    __tablename__ = "canonical_admissions_cycles"
    __table_args__ = (
        UniqueConstraint("release_id", "institution_slug", "cycle", name="uq_canonical_admissions_cycle"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    release_id: Mapped[str] = mapped_column(String(36), ForeignKey("data_releases.release_id"), index=True)
    institution_slug: Mapped[str] = mapped_column(String(64), index=True)
    cycle: Mapped[str] = mapped_column(String(16))
    payload_json: Mapped[str] = mapped_column(Text)


class CanonicalDeadline(Base):
    __tablename__ = "canonical_deadlines"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    release_id: Mapped[str] = mapped_column(String(36), ForeignKey("data_releases.release_id"), index=True)
    institution_slug: Mapped[str] = mapped_column(String(64), index=True)
    cycle: Mapped[str] = mapped_column(String(16))
    plan: Mapped[str] = mapped_column(String(32))
    deadline_date: Mapped[str] = mapped_column(String(16))
    source_url: Mapped[str] = mapped_column(String(1024))
    payload_json: Mapped[str] = mapped_column(Text)


class CanonicalTransferAgreement(Base):
    __tablename__ = "canonical_transfer_agreements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    release_id: Mapped[str] = mapped_column(String(36), ForeignKey("data_releases.release_id"), index=True)
    institution_slug: Mapped[str] = mapped_column(String(64), index=True)
    payload_json: Mapped[str] = mapped_column(Text)


class CanonicalEssayPrompt(Base):
    __tablename__ = "canonical_essay_prompts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    release_id: Mapped[str] = mapped_column(String(36), ForeignKey("data_releases.release_id"), index=True)
    institution_slug: Mapped[str] = mapped_column(String(64), index=True)
    cycle: Mapped[str] = mapped_column(String(16))
    payload_json: Mapped[str] = mapped_column(Text)
