from datetime import UTC, datetime
from typing import Any, get_args

from sqlalchemy import CheckConstraint, DateTime, Dialect, String, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

from src.db import Base
from src.models.ids import new_uuid, utcnow


class UtcDateTime(TypeDecorator[datetime]):
    """A timestamp that is always UTC in Python. SQLite would otherwise drop the time zone."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Timestamps need a time zone. Use utcnow().")
        return value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class AppendOnlyEntity(Base):
    """A row that is inserted and never edited, such as a snapshot, a token or an activity day."""

    __abstract__ = True

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid, sort_order=-1)
    created_at: Mapped[datetime] = mapped_column(
        UtcDateTime, default=utcnow, server_default=func.now(), sort_order=1000
    )


class BaseEntity(AppendOnlyEntity):
    """A row that can be edited. `updated_at` moves by itself whenever a column changes."""

    __abstract__ = True

    updated_at: Mapped[datetime] = mapped_column(
        UtcDateTime, default=utcnow, onupdate=utcnow, server_default=func.now(), sort_order=1001
    )


def one_of(column: str, values: Any) -> CheckConstraint:
    """Limit a text column to the values of a `Literal` type."""
    allowed = ", ".join(f"'{value}'" for value in get_args(values))
    return CheckConstraint(f"{column} IN ({allowed})", name=column)
