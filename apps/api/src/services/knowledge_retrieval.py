from src.repositories.institution import InstitutionRepository
from src.repositories.pathway import PathwayRepository
from src.schemas.api import InstitutionDetail, TransferPathway
from src.shared.citation import SourceCitation


class KnowledgeRetrievalService:
    def __init__(
        self,
        institutions: InstitutionRepository,
        pathways: PathwayRepository,
    ) -> None:
        self._institutions = institutions
        self._pathways = pathways

    async def retrieve(self, query: str) -> tuple[list[InstitutionDetail], list[TransferPathway], list[SourceCitation]]:
        needle = query.casefold()
        institutions = await self._institutions.list_all()
        pathways = await self._pathways.list_all()
        matched_schools = [
            school
            for school in institutions
            if school.slug in needle
            or school.name.en.casefold() in needle
            or any(token in needle for token in _tokens(school))
        ]
        if not matched_schools:
            matched_schools = institutions[:3]
        matched_ids = {school.id for school in matched_schools}
        matched_pathways = [
            path
            for path in pathways
            if path.collegeId in matched_ids
            or path.universityId in matched_ids
            or path.majorId.replace("-", " ") in needle
        ]
        citations: list[SourceCitation] = []
        for school in matched_schools:
            citations.extend(school.citations)
        for path in matched_pathways:
            citations.append(path.citation)
        unique: dict[str, SourceCitation] = {}
        for citation in citations:
            unique[citation.sourceUrl + citation.snippet] = citation
        return matched_schools, matched_pathways, list(unique.values())[:6]


def _tokens(school: InstitutionDetail) -> list[str]:
    aliases = {
        "uc-berkeley": ["berkeley", "伯克利"],
        "ucla": ["ucla", "洛杉矶"],
        "ucsd": ["ucsd", "uc san diego", "圣地亚哥"],
        "uc-davis": ["davis", "戴维斯"],
        "stanford": ["stanford", "斯坦福"],
        "mit": ["mit", "麻省理工"],
        "cmu": ["cmu", "carnegie", "卡内基"],
        "nyu": ["nyu", "纽约大学"],
        "umich": ["michigan", "密歇根"],
        "de-anza": ["de anza", "deanza", "德安扎"],
        "smc": ["santa monica", "smc", "圣莫尼卡"],
        "dvc": ["diablo", "dvc", "迪亚波罗"],
    }
    return aliases.get(school.id, [school.slug])
