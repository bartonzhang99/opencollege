import json
from collections.abc import Callable

from src.models.ids import new_uuid, utcnow
from src.models.orm import StudentProfileRecord
from src.modules.auth.dtos.user import UserDto
from src.repositories.student_profile import StudentProfileRepository
from src.schemas.api import StudentProfile
from src.schemas.auth import SavedProfileResponse


class ProfileError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class ProfileService:
    def __init__(self, profiles: StudentProfileRepository) -> None:
        self._profiles = profiles

    async def save(
        self,
        profile: StudentProfile,
        *,
        user: UserDto | None,
        profile_id: str | None,
    ) -> SavedProfileResponse:
        if user is not None:
            existing = None
            if profile_id:
                existing = await self._profiles.get_by_id(profile_id)
                if existing is not None and existing.user_id not in {None, user.id}:
                    raise ProfileError(403, "This profile belongs to another account")
            if existing is None:
                existing = await self._profiles.get_latest_for_user(user.id)
            if existing is None:
                existing = await self._create(profile, user_id=user.id)
            else:
                await self._profiles.save_payload(existing, profile, user_id=user.id)
            return self._to_response(existing)

        if profile_id:
            existing = await self._profiles.get_by_id(profile_id)
            if existing is None:
                raise ProfileError(404, "Profile not found")
            if existing.user_id is not None:
                raise ProfileError(401, "Sign in to update this saved profile")
            await self._profiles.save_payload(existing, profile, user_id=None)
            return self._to_response(existing)

        created = await self._create(profile, user_id=None)
        return self._to_response(created)

    async def get(self, profile_id: str, *, user: UserDto | None) -> SavedProfileResponse:
        record = await self._profiles.get_by_id(profile_id)
        if record is None:
            raise ProfileError(404, "Profile not found")
        if record.user_id is None:
            return self._to_response(record)
        if user is None or user.id != record.user_id:
            raise ProfileError(404, "Profile not found")
        return self._to_response(record)

    async def get_for_user(self, user: UserDto) -> SavedProfileResponse | None:
        record = await self._profiles.get_latest_for_user(user.id)
        if record is None:
            return None
        return self._to_response(record)

    async def find_latest_profile_id(self, user_id: str) -> str | None:
        record = await self._profiles.get_latest_for_user(user_id)
        return record.id if record is not None else None

    async def claim_anonymous_profile(self, profile_id: str, user_id: str) -> None:
        """Give a visitor's profile to an account that has none yet.

        The latest profile is the one an account shows, and visiting a page signed out creates a
        starter profile. Claiming it for an account with a profile would hide the student's work.
        """
        if await self.find_latest_profile_id(user_id) is not None:
            return
        await self._profiles.claim_if_unattached(profile_id, user_id)

    async def ensure_profile(
        self,
        profile: StudentProfile,
        *,
        user: UserDto | None,
        profile_id: str | None,
    ) -> SavedProfileResponse:
        if profile_id:
            existing = await self._profiles.get_by_id(profile_id)
            if existing is not None:
                return await self.get(profile_id, user=user)
            await self._profiles.insert_if_absent(
                self._new_record(profile_id, profile, user_id=user.id if user else None)
            )
            return await self.get(profile_id, user=user)
        return await self.save(profile, user=user, profile_id=None)

    async def find_accessible_profile_id(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
    ) -> str | None:
        """Return the profile this caller may use, or None when it is missing or someone else's.

        Every feature keyed by `profile_id` must resolve it here before reading or writing.
        """
        if profile_id:
            try:
                return (await self.get(profile_id, user=user)).id
            except ProfileError:
                pass
        return await self.find_latest_profile_id(user.id) if user is not None else None

    async def resolve_or_create_profile_id(
        self,
        *,
        user: UserDto | None,
        profile_id: str | None,
        new_profile: Callable[[], StudentProfile],
    ) -> str:
        found = await self.find_accessible_profile_id(user=user, profile_id=profile_id)
        if found is None and user is not None:
            # Parallel first requests must not each create a profile for the same account.
            await self._profiles.lock_owner(user.id)
            found = await self.find_accessible_profile_id(user=user, profile_id=profile_id)
        if found is not None:
            return found
        return (await self.ensure_profile(new_profile(), user=user, profile_id=profile_id)).id

    async def lock_profile(self, profile_id: str) -> None:
        """Serialize check-then-insert work for one profile until the transaction ends."""
        await self._profiles.lock_by_id(profile_id)

    async def _create(self, profile: StudentProfile, *, user_id: str | None) -> StudentProfileRecord:
        return await self._profiles.add(self._new_record(new_uuid(), profile, user_id=user_id))

    def _new_record(
        self,
        profile_id: str,
        profile: StudentProfile,
        *,
        user_id: str | None,
    ) -> StudentProfileRecord:
        now = utcnow()
        return StudentProfileRecord(
            id=profile_id,
            user_id=user_id,
            payload=json.dumps(profile.model_dump(mode="json")),
            created_at=now,
            updated_at=now,
        )

    def _to_response(self, record: StudentProfileRecord) -> SavedProfileResponse:
        return SavedProfileResponse(
            id=record.id,
            user_id=record.user_id,
            profile=self._profiles.parse_profile(record),
        )
