"""Explore catalog assembled from modular data/ manifests."""

from src.data.citations import (
    ASSIST,
    BERKELEY,
    CAL_GETC,
    CMU,
    DEANZA,
    DVC,
    F1,
    MIT,
    NYU,
    SMC,
    STANFORD,
    TAG,
    UCLA,
    UCDAVIS,
    UCSD,
    UC_APPLY,
    UC_TRANSFER,
    UMICH,
    cite,
)
from src.data.loader import load_shared, ordered_colleges, ordered_universities
from src.schemas.api import (
    CourseRequirement,
    Deadline,
    InstitutionDetail,
    LocalizedText,
    Major,
    Requirement,
    SourceCitation,
    TransferPathway,
)


def L(en: str, zh: str) -> LocalizedText:
    return LocalizedText.model_validate({"en": en, "zh-Hans": zh})


def visa_checklist() -> list[Requirement]:
    return [Requirement.model_validate(item) for item in load_shared("visa-checklist.json")]


def uc_deadlines(citation: SourceCitation) -> list[Deadline]:
    return [Deadline(plan="UC", date="2027-11-30", citation=citation)]


def course(
    code: str,
    en: str,
    zh: str,
    units: float,
    area: str,
    citation: SourceCitation,
) -> CourseRequirement:
    return CourseRequirement(
        code=code,
        title=L(en, zh),
        units=units,
        area=area,
        citation=citation,
    )


MAJORS = [Major.model_validate(item) for item in load_shared("explore-majors.json")]

INSTITUTIONS: list[InstitutionDetail] = [
    InstitutionDetail.model_validate(record["explore"])
    for record in ordered_universities("exploreUniversities")
] + [
    InstitutionDetail.model_validate(record["explore"])
    for record in ordered_colleges("exploreColleges")
]

PATHWAYS: list[TransferPathway] = [
    TransferPathway.model_validate(item) for item in load_shared("explore-pathways.json")
]

KB_SOURCES = load_shared("kb-sources.json")

# Re-export citation helpers so existing imports from catalog keep working.
__all__ = [
    "ASSIST",
    "BERKELEY",
    "CAL_GETC",
    "CMU",
    "DEANZA",
    "DVC",
    "F1",
    "INSTITUTIONS",
    "KB_SOURCES",
    "MAJORS",
    "MIT",
    "NYU",
    "PATHWAYS",
    "SMC",
    "STANFORD",
    "TAG",
    "UCDAVIS",
    "UCLA",
    "UCSD",
    "UC_APPLY",
    "UC_TRANSFER",
    "UMICH",
    "cite",
    "course",
    "uc_deadlines",
    "visa_checklist",
]
