from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.db import Base
from src.models.ids import new_uuid, utcnow


class Institution(Base):
    __tablename__ = "institutions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    kind: Mapped[str] = mapped_column(String(32), index=True)
    payload: Mapped[str] = mapped_column(Text)


class Major(Base):
    __tablename__ = "majors"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    payload: Mapped[str] = mapped_column(Text)


class Pathway(Base):
    __tablename__ = "pathways"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    college_id: Mapped[str] = mapped_column(String(64), index=True)
    university_id: Mapped[str] = mapped_column(String(64), index=True)
    major_id: Mapped[str] = mapped_column(String(64), index=True)
    tag_eligible: Mapped[bool] = mapped_column(Boolean, default=False)
    payload: Mapped[str] = mapped_column(Text)


class KbSource(Base):
    __tablename__ = "kb_sources"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(256))
    url: Mapped[str] = mapped_column(String(512))
    cycle_year: Mapped[str] = mapped_column(String(32))
    last_fetched_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    diff_status: Mapped[str] = mapped_column(String(32), default="new")
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    publish_state: Mapped[str] = mapped_column(String(32), default="published")
    payload: Mapped[str] = mapped_column(Text, default="{}")


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    started_at: Mapped[str] = mapped_column(String(64))
    finished_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
    summary: Mapped[str] = mapped_column(Text, default="{}")


class StudentProfileRecord(Base):
    __tablename__ = "student_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )
    payload: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AnonymousCounselorUsage(Base):
    __tablename__ = "anonymous_counselor_usage"

    id: Mapped[str] = mapped_column(String(160), primary_key=True)
    queries_used: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
