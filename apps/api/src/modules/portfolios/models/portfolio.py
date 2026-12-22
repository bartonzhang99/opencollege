from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.db import Base
from src.models.ids import new_uuid, utcnow


class SchoolPortfolioRecord(Base):
    __tablename__ = "school_portfolios"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    profile_id: Mapped[str] = mapped_column(String(36), index=True)
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    name_en: Mapped[str] = mapped_column(String(120))
    name_zh: Mapped[str] = mapped_column(String(120))
    pathway: Mapped[str] = mapped_column(String(32))
    entry_term: Mapped[str] = mapped_column(String(32))
    major_slug: Mapped[str] = mapped_column(String(64))
    cc_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PortfolioSchoolRecord(Base):
    __tablename__ = "portfolio_schools"
    __table_args__ = (UniqueConstraint("portfolio_id", "school_id", name="uq_portfolio_school"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    portfolio_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school_portfolios.id", ondelete="CASCADE"),
        index=True,
    )
    school_id: Mapped[str] = mapped_column(String(64), index=True)
    tier: Mapped[str] = mapped_column(String(16))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class PortfolioStepRecord(Base):
    __tablename__ = "portfolio_steps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    portfolio_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school_portfolios.id", ondelete="CASCADE"),
        index=True,
    )
    school_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    template_key: Mapped[str | None] = mapped_column(String(80), nullable=True)
    stage: Mapped[str] = mapped_column(String(24))
    scope: Mapped[str] = mapped_column(String(24))
    title_en: Mapped[str] = mapped_column(String(240))
    title_zh: Mapped[str] = mapped_column(String(240))
    tip_en: Mapped[str] = mapped_column(Text, default="")
    tip_zh: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="todo")
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    minutes: Mapped[int] = mapped_column(Integer, default=20)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False)
    source_label: Mapped[str | None] = mapped_column(String(180), nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PortfolioActivityDayRecord(Base):
    __tablename__ = "portfolio_activity_days"
    __table_args__ = (UniqueConstraint("profile_id", "activity_date", name="uq_portfolio_activity_day"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    profile_id: Mapped[str] = mapped_column(String(36), index=True)
    activity_date: Mapped[date] = mapped_column(Date)
