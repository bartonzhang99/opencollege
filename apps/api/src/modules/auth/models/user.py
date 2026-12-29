from collections.abc import Mapping
from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.modules.auth.dtos.user import PlanTier, PreferredLocale
from src.shared.entity import BaseEntity, UtcDateTime, one_of
from src.shared.history import HistoryEntity, HistoryTracked


class UserHistory(HistoryEntity):
    __tablename__ = "users_history"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)


class User(HistoryTracked, BaseEntity):
    __tablename__ = "users"
    __history_model__ = UserHistory
    # Never add the password hash or the Google id.
    __history_columns__ = frozenset({"plan_tier", "is_active"})
    __table_args__ = (one_of("plan_tier", PlanTier), one_of("preferred_locale", PreferredLocale))

    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    # Set once the person proved that they own the email, with a code or through Google.
    email_verified_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    google_sub: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    preferred_locale: Mapped[str] = mapped_column(String(16), default="en")
    plan_tier: Mapped[str] = mapped_column(String(32), default="free")
    counselor_queries_used: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Access tokens carry this number. Raising it cancels every access token issued before.
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    def history_owner(self) -> Mapping[str, str]:
        return {"user_id": self.id}
