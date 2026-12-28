from collections.abc import Mapping
from datetime import datetime

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.db import Base
from src.models.ids import utcnow
from src.shared.entity import BaseEntity, UtcDateTime
from src.shared.history import HistoryTracked, ProfileHistoryEntity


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


class StudentProfileHistory(ProfileHistoryEntity):
    __tablename__ = "student_profiles_history"


class StudentProfileRecord(HistoryTracked, BaseEntity):
    __tablename__ = "student_profiles"
    __history_model__ = StudentProfileHistory

    user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    payload: Mapped[str] = mapped_column(Text)

    def history_owner(self) -> Mapping[str, str]:
        return {"profile_id": self.id}


class AnonymousCounselorUsage(Base):
    __tablename__ = "anonymous_counselor_usage"

    id: Mapped[str] = mapped_column(String(160), primary_key=True)
    queries_used: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow, onupdate=utcnow)
