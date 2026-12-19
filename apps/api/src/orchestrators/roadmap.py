from src.repositories.institution import InstitutionRepository
from src.repositories.pathway import PathwayRepository
from src.schemas.api import CcTransferProfile, Roadmap, StudentProfile, UndergradProfile
from src.services.roadmap import RoadmapService


class RoadmapOrchestrator:
    def __init__(
        self,
        institutions: InstitutionRepository,
        pathways: PathwayRepository,
        roadmaps: RoadmapService,
    ) -> None:
        self._institutions = institutions
        self._pathways = pathways
        self._roadmaps = roadmaps

    async def build(self, profile: StudentProfile) -> Roadmap:
        if isinstance(profile, UndergradProfile):
            schools = []
            for school_id in profile.targetSchoolIds:
                school = await self._institutions.get_by_id(school_id)
                if school is not None:
                    schools.append(school)
            if not schools:
                schools = [
                    item
                    for item in await self._institutions.list_all()
                    if item.kind == "university"
                ][:4]
            return self._roadmaps.build_undergrad(profile, schools)

        assert isinstance(profile, CcTransferProfile)
        pathways = await self._pathways.list_filtered(
            college_id=profile.collegeId,
            major_id=profile.intendedMajor,
        )
        if profile.targetSchoolIds:
            pathways = [path for path in pathways if path.universityId in profile.targetSchoolIds]
        if not pathways:
            pathways = await self._pathways.list_filtered(college_id=profile.collegeId)
        return self._roadmaps.build_transfer(profile, pathways)
