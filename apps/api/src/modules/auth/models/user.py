from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.modules.auth.dtos.user import PlanTier, PreferredLocale
from src.shared.entity import BaseEntity, one_of


class User(BaseEntity):
    __tablename__ = "users"
    __table_args__ = (one_of("plan_tier", PlanTier), one_of("preferred_locale", PreferredLocale))

    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    google_sub: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    preferred_locale: Mapped[str] = mapped_column(String(16), default="en")
    plan_tier: Mapped[str] = mapped_column(String(32), default="free")
    counselor_queries_used: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
