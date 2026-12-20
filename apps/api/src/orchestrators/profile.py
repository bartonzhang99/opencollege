from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.dtos.user import UserDto
from src.schemas.api import StudentProfile
from src.schemas.auth import SavedProfileResponse
from src.services.profile import ProfileError, ProfileService


class ProfileOrchestrator:
    def __init__(self, session: AsyncSession, profiles: ProfileService) -> None:
        self._session = session
        self._profiles = profiles

    async def save(
        self,
        profile: StudentProfile,
        *,
        user: UserDto | None,
        profile_id: str | None,
    ) -> SavedProfileResponse:
        try:
            result = await self._profiles.save(profile, user=user, profile_id=profile_id)
            await self._session.commit()
            return result
        except ProfileError:
            await self._session.rollback()
            raise

    async def get(self, profile_id: str, *, user: UserDto | None) -> SavedProfileResponse:
        return await self._profiles.get(profile_id, user=user)

    async def get_for_user(self, user: UserDto) -> SavedProfileResponse | None:
        return await self._profiles.get_for_user(user)
