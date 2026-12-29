from datetime import datetime

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.modules.auth.dtos.email_code import EmailCodePurpose
from src.shared.entity import AppendOnlyEntity, UtcDateTime, one_of


class EmailCode(AppendOnlyEntity):
    """A 6-digit code sent to an account's email. Only the newest code per purpose can be used."""

    __tablename__ = "email_codes"
    __table_args__ = (one_of("purpose", EmailCodePurpose),)

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    purpose: Mapped[str] = mapped_column(String(32))
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
