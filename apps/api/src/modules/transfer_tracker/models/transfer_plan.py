from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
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
    target_school_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    current_gpa: Mapped[float] = mapped_column(Float, default=0.0)
    completed_transferable_units: Mapped[float] = mapped_column(Float, default=0.0)
    english_completed_count: Mapped[int] = mapped_column(Integer, default=0)
    math_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    course_statuses_json: Mapped[str] = mapped_column(Text, default="{}")
    cal_getc_statuses_json: Mapped[str] = mapped_column(Text, default="{}")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
