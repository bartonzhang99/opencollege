from datetime import date

from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.modules.application_plan.dtos.plan import Pathway, TaskStatus
from src.shared.entity import BaseEntity, one_of


class ApplicationPlanRecord(BaseEntity):
    __tablename__ = "application_plans"
    __table_args__ = (one_of("pathway", Pathway),)

    profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("student_profiles.id", ondelete="CASCADE"), unique=True, index=True
    )
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    pathway: Mapped[str] = mapped_column(String(32))
    entry_term: Mapped[str] = mapped_column(String(32))
    major_slug: Mapped[str] = mapped_column(String(64))
    target_school_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    cc_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class ApplicationPlanTaskRecord(BaseEntity):
    __tablename__ = "application_plan_tasks"
    __table_args__ = (
        UniqueConstraint("plan_id", "template_key", name="uq_application_plan_tasks_template"),
        one_of("status", TaskStatus),
    )

    plan_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("application_plans.id", ondelete="CASCADE"),
        index=True,
    )
    school_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    template_key: Mapped[str | None] = mapped_column(String(80), nullable=True)
    title_en: Mapped[str] = mapped_column(String(240))
    title_zh: Mapped[str] = mapped_column(String(240))
    description_en: Mapped[str] = mapped_column(Text, default="")
    description_zh: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="todo")
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    citation_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False)
    estimated_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
