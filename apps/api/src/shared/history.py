"""Keep the old version of a row whenever it is changed or deleted.

A model opts in by extending `HistoryTracked` and naming its history table. The hook below then
writes to that table in the same transaction as the change.
"""

from collections.abc import Mapping
from datetime import date, timedelta
from typing import Any, ClassVar, Literal

from sqlalchemy import (
    JSON,
    ColumnElement,
    ForeignKey,
    Integer,
    ScalarSelect,
    String,
    UniqueConstraint,
    delete,
    event,
    func,
    insert,
    inspect,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, ORMExecuteState, Session, UOWTransaction, declared_attr, mapped_column

from src.db import Base
from src.models.ids import utcnow
from src.shared.entity import AppendOnlyEntity, one_of

Operation = Literal["update", "delete"]

_CHANGED_BY = "changed_by"
_SKIP_HISTORY = "skip_history"

# Pass to a bulk UPDATE that changes no tracked column, such as one that only takes a row lock.
SKIP_HISTORY = {_SKIP_HISTORY: True}


class HistoryEntity(AppendOnlyEntity):
    """The values a row had before one change. `created_at` is when the change was made."""

    __abstract__ = True

    # No foreign key: the history of a deleted row outlives the row.
    entity_id: Mapped[str] = mapped_column(String(36))
    version: Mapped[int] = mapped_column(Integer)
    operation: Mapped[str] = mapped_column(String(16))
    # The signed-in user who made the change. Empty for a signed-out student.
    changed_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSON)

    @declared_attr.directive
    @classmethod
    def __table_args__(cls) -> tuple[Any, ...]:
        return (UniqueConstraint("entity_id", "version"), one_of("operation", Operation))


class ProfileHistoryEntity(HistoryEntity):
    """History that belongs to a student profile, and is erased with it."""

    __abstract__ = True

    profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("student_profiles.id", ondelete="CASCADE"), index=True
    )


class HistoryTracked:
    """Mixin for a model whose old versions are kept."""

    __history_model__: ClassVar[type[HistoryEntity]]
    # Limit history to these columns. None keeps every column.
    __history_columns__: ClassVar[frozenset[str] | None] = None

    def history_owner(self) -> Mapping[str, str | ScalarSelect[str]]:
        """The history table's owner column and its value. Deleting the owner erases the history."""
        raise NotImplementedError


def record_changes_as(session: AsyncSession, user_id: str) -> None:
    """Name the user that this session's history rows are written for."""
    session.info[_CHANGED_BY] = user_id


async def delete_tracked(session: AsyncSession, model: type[Base], *where: ColumnElement[bool]) -> None:
    """Load the rows, then delete them, so that their history is kept."""
    for row in (await session.execute(select(model).where(*where))).scalars().all():
        await session.delete(row)
    await session.flush()


async def purge_history(session: AsyncSession, keep_days: int) -> None:
    """Delete history older than `keep_days`."""
    cutoff = utcnow() - timedelta(days=keep_days)
    for mapper in Base.registry.mappers:
        if issubclass(mapper.class_, HistoryEntity):
            await session.execute(delete(mapper.class_).where(mapper.class_.created_at < cutoff))


def _json_value(value: Any) -> Any:
    return value.isoformat() if isinstance(value, date) else value


def _values_before(row: Any) -> tuple[dict[str, Any], bool]:
    """Return the row's values before this flush, and whether any of them changed."""
    kept = row.__history_columns__
    values: dict[str, Any] = {}
    changed = False
    state = inspect(row)
    for attribute in state.mapper.column_attrs:
        name = attribute.key
        # The flush has already moved `updated_at`, so its old value is gone.
        if name == "updated_at" or (kept is not None and name not in kept):
            continue
        history = state.attrs[name].history
        if history.added and not history.deleted:
            raise RuntimeError(f"Load {type(row).__name__}.{name} before changing it, so its history can be kept")
        changed = changed or history.has_changes()
        values[name] = _json_value(history.deleted[0] if history.deleted else getattr(row, name))
    return values, changed


def _write(session: Session, row: Any, operation: Operation, snapshot: dict[str, Any]) -> None:
    history: Any = row.__history_model__
    # The change itself has locked the row by now, so no other session can take the same version.
    latest = select(func.coalesce(func.max(history.version), 0)).where(history.entity_id == row.id)
    session.connection().execute(
        insert(history.__table__).values(
            entity_id=row.id,
            version=latest.scalar_subquery() + 1,
            operation=operation,
            changed_by=session.info.get(_CHANGED_BY),
            snapshot=snapshot,
            **row.history_owner(),
        )
    )


@event.listens_for(Session, "after_flush")
def _keep_history(session: Session, _context: UOWTransaction) -> None:
    for row in session.dirty:
        if isinstance(row, HistoryTracked):
            snapshot, changed = _values_before(row)
            if changed:
                _write(session, row, "update", snapshot)
    for row in session.deleted:
        # A profile or account is erased together with its history.
        if isinstance(row, HistoryTracked) and row.id not in row.history_owner().values():  # type: ignore[attr-defined]
            _write(session, row, "delete", _values_before(row)[0])


@event.listens_for(Session, "do_orm_execute")
def _reject_bulk_changes(state: ORMExecuteState) -> None:
    """A bulk UPDATE or DELETE never loads the rows, so their history would be lost."""
    if not (state.is_update or state.is_delete) or state.execution_options.get(_SKIP_HISTORY):
        return
    mapper = state.bind_mapper
    if mapper is not None and issubclass(mapper.class_, HistoryTracked):
        raise RuntimeError(f"{mapper.class_.__name__} keeps history: load its rows, or use delete_tracked()")
