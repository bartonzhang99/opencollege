from src.repositories.institution import InstitutionRepository
from src.repositories.pathway import PathwayRepository
from src.schemas.api import InstitutionDetail, InstitutionSummary, Major, TransferPathway


class InstitutionService:
    def __init__(
        self,
        institutions: InstitutionRepository,
        pathways: PathwayRepository,
    ) -> None:
        self._institutions = institutions
        self._pathways = pathways

    async def list_summaries(self) -> list[InstitutionSummary]:
        details = await self._institutions.list_all()
        return [self._to_summary(item) for item in details]

    async def get_detail(self, slug: str) -> InstitutionDetail | None:
        detail = await self._institutions.get_by_slug(slug)
        if detail is None:
            return None
        related = await self._pathways.list_filtered(
            college_id=detail.id if detail.kind == "community_college" else None,
            university_id=detail.id if detail.kind == "university" else None,
        )
        return detail.model_copy(update={"pathways": related})

    async def list_majors(self) -> list[Major]:
        return await self._institutions.list_majors()

    async def explore(
        self,
        *,
        track: str | None,
        query: str | None,
        major: str | None,
        tag_only: bool,
        college_id: str | None,
        university_id: str | None,
    ) -> tuple[list[InstitutionSummary], list[TransferPathway]]:
        institutions = await self._institutions.list_all()
        pathways = await self._pathways.list_filtered(
            college_id=college_id,
            university_id=university_id,
            major_id=major,
            tag_only=tag_only,
        )
        summaries = [self._to_summary(item) for item in institutions]
        if track:
            summaries = [item for item in summaries if track in item.tracks]
        if query:
            needle = query.casefold()
            summaries = [
                item
                for item in summaries
                if needle in item.name.en.casefold()
                or needle in item.name.zh_hans.casefold()
                or needle in item.city.casefold()
                or needle in item.slug
            ]
        if tag_only:
            summaries = [item for item in summaries if item.tagParticipates]
        if major or college_id or university_id:
            related_ids = {path.collegeId for path in pathways} | {path.universityId for path in pathways}
            if related_ids:
                summaries = [item for item in summaries if item.id in related_ids or item.kind == "university" and track == "undergrad"]
                if track != "undergrad":
                    summaries = [item for item in summaries if item.id in related_ids]
        return summaries, pathways

    def _to_summary(self, detail: InstitutionDetail) -> InstitutionSummary:
        return InstitutionSummary(
            id=detail.id,
            slug=detail.slug,
            name=detail.name,
            kind=detail.kind,
            city=detail.city,
            state=detail.state,
            tracks=detail.tracks,
            tagParticipates=detail.tagParticipates,
        )
