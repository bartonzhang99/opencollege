from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.db import Base
from src.models.ids import new_uuid, utcnow


class TransferPlanRecord(Base):
    __tablename__ = "transfer_plans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    profile_id: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    cc_id: Mapped[str] = mapped_column(String(64))
    major_slug: Mapped[str] = mapped_column(String(64))
    current_gpa: Mapped[float] = mapped_column(Float, default=0.0)
    completed_transferable_units: Mapped[float] = mapped_column(Float, default=0.0)
    english_completed_count: Mapped[int] = mapped_column(Integer, default=0)
    math_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class TransferPlanSchoolRecord(Base):
    __tablename__ = "transfer_plan_schools"
    __table_args__ = (UniqueConstraint("plan_id", "school_id", name="uq_transfer_plan_school"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    plan_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transfer_plans.id", ondelete="CASCADE"),
        index=True,
    )
    school_id: Mapped[str] = mapped_column(String(64), index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class TransferCourseProgressRecord(Base):
    __tablename__ = "transfer_course_progress"
    __table_args__ = (UniqueConstraint("plan_id", "requirement_id", name="uq_transfer_course_progress"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    plan_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transfer_plans.id", ondelete="CASCADE"),
        index=True,
    )
    requirement_id: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(24), default="not_started")
    grade: Mapped[str | None] = mapped_column(String(8), nullable=True)


class TransferCalGetcProgressRecord(Base):
    __tablename__ = "transfer_cal_getc_progress"
    __table_args__ = (UniqueConstraint("plan_id", "area_id", name="uq_transfer_cal_getc_progress"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    plan_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transfer_plans.id", ondelete="CASCADE"),
        index=True,
    )
    area_id: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(24), default="not_started")
    grade: Mapped[str | None] = mapped_column(String(8), nullable=True)
