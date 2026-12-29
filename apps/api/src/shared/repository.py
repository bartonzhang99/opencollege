from abc import ABC, abstractmethod
from typing import Any, ClassVar

from sqlalchemy import Select, inspect, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.entity import AppendOnlyEntity

BASE_COLUMNS = frozenset({"id", "created_at", "updated_at"})


class EntityRepository[EntityT: AppendOnlyEntity, DtoT](ABC):
    """Find, insert and update one table. A subclass names the model and its two mappers."""

    model: ClassVar[type[Any]]
    # Columns that `update` leaves alone, such as counters that change with one atomic statement.
    never_updated: ClassVar[frozenset[str]] = frozenset()

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @abstractmethod
    def _to_dto(self, entity: EntityT) -> DtoT: ...

    @abstractmethod
    def _to_entity(self, dto: DtoT) -> EntityT: ...

    async def find_by_id(self, entity_id: str) -> DtoT | None:
        return await self._first(select(self.model).where(self.model.id == entity_id))

    async def insert(self, dto: DtoT) -> DtoT:
        return (await self.insert_many([dto]))[0]

    async def insert_many(self, dtos: list[DtoT]) -> list[DtoT]:
        entities = [self._to_entity(dto) for dto in dtos]
        self._session.add_all(entities)
        await self._session.flush()
        return [self._to_dto(entity) for entity in entities]

    async def update(self, dto: DtoT) -> DtoT:
        """Save every column that `_to_entity` fills, except ids, timestamps and `never_updated`."""
        changed = self._to_entity(dto)
        # Load the row first, so that history can keep its old values.
        entity = (await self._session.execute(select(self.model).where(self.model.id == changed.id))).scalar_one()
        skipped = BASE_COLUMNS | self.never_updated
        for column in inspect(self.model).column_attrs:
            if column.key not in skipped:
                setattr(entity, column.key, getattr(changed, column.key))
        await self._session.flush()
        return self._to_dto(entity)

    async def _first(self, query: Select[tuple[EntityT]]) -> DtoT | None:
        entity = (await self._session.execute(query.limit(1))).scalars().first()
        return self._to_dto(entity) if entity is not None else None

    async def _list(self, query: Select[tuple[EntityT]]) -> list[DtoT]:
        return [self._to_dto(entity) for entity in (await self._session.execute(query)).scalars()]
