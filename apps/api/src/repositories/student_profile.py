import json

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.orm import StudentProfileRecord, utcnow
from src.modules.auth.models.user import User
from src.schemas.api import StudentProfile
from src.shared.sql import upsert


class StudentProfileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, profile_id: str) -> StudentProfileRecord | None:
        result = await self._session.execute(
            select(StudentProfileRecord).where(StudentProfileRecord.id == profile_id)
        )
        return result.scalar_one_or_none()

    async def get_latest_for_user(self, user_id: str) -> StudentProfileRecord | None:
        result = await self._session.execute(
            select(StudentProfileRecord)
            .where(StudentProfileRecord.user_id == user_id)
            .order_by(StudentProfileRecord.updated_at.desc())
        )
        return result.scalars().first()

    async def add(self, record: StudentProfileRecord) -> StudentProfileRecord:
        self._session.add(record)
        await self._session.flush()
        return record

    async def insert_if_absent(self, record: StudentProfileRecord) -> None:
        await self._session.execute(
            upsert(self._session, StudentProfileRecord)
            .values(
                id=record.id,
                user_id=record.user_id,
                payload=record.payload,
                created_at=record.created_at,
                updated_at=record.updated_at,
            )
            .on_conflict_do_nothing(index_elements=[StudentProfileRecord.id])
        )

    async def lock_by_id(self, profile_id: str) -> None:
        # A no-op UPDATE takes the row lock on Postgres and the write lock on SQLite,
        # which has no SELECT ... FOR UPDATE.
        await self._session.execute(
            update(StudentProfileRecord)
            .where(StudentProfileRecord.id == profile_id)
            .values(updated_at=StudentProfileRecord.updated_at)
            .execution_options(synchronize_session=False)
        )

    async def lock_owner(self, user_id: str) -> None:
        await self._session.execute(
            update(User)
            .where(User.id == user_id)
            .values(updated_at=User.updated_at)
            .execution_options(synchronize_session=False)
        )

    async def save_payload(
        self,
        record: StudentProfileRecord,
        profile: StudentProfile,
        *,
        user_id: str | None,
    ) -> StudentProfileRecord:
        record.payload = json.dumps(profile.model_dump(mode="json"))
        record.user_id = user_id
        record.updated_at = utcnow()
        await self._session.flush()
        return record

    async def claim_if_unattached(self, profile_id: str, user_id: str) -> StudentProfileRecord | None:
        record = await self.get_by_id(profile_id)
        if record is None or record.user_id is not None:
            return None
        record.user_id = user_id
        record.updated_at = utcnow()
        await self._session.flush()
        return record

    def parse_profile(self, record: StudentProfileRecord) -> StudentProfile:
        from pydantic import TypeAdapter

        adapter: TypeAdapter[StudentProfile] = TypeAdapter(StudentProfile)
        return adapter.validate_python(json.loads(record.payload))
