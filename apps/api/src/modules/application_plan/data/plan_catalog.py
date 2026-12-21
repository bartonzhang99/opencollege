"""Deadline-backed school, major, and citation catalog for My Plan setup."""

from __future__ import annotations

from typing import Literal, TypedDict, cast

from src.data.gold_cache import gold_list
from src.data.loader import load_shared, ordered_colleges, ordered_universities
from src.modules.application_plan.dtos.plan import Pathway, SchoolKind

_PLAN = load_shared("plan-citations.json")
CYCLE = str(_PLAN["cycleYear"])
VERIFIED = str(_PLAN["lastVerified"])
_CITATIONS = _PLAN["citations"]


class Localized(TypedDict):
    en: str
    zh_Hans: str


class Citation(TypedDict):
    sourceName: str
    sourceUrl: str
    cycleYear: str
    lastVerified: str
    snippet: str


class SchoolRecord(TypedDict):
    id: str
    name: Localized
    kind: SchoolKind
    tag_participates: bool
    pathways: list[Pathway]
    citation: Citation
    early_plan: Literal["EA", "ED", "REA"] | None
    early_month: int | None
    early_day: int | None
    regular_month: int
    regular_day: int
    uses_common_app: bool
    uses_uc_app: bool


class CollegeRecord(TypedDict):
    id: str
    name: Localized
    citation: Citation


class MajorRecord(TypedDict):
    slug: str
    name: Localized


def L(en: str, zh: str) -> Localized:
    return {"en": en, "zh_Hans": zh}


def cite(source_name: str, url: str, snippet: str) -> Citation:
    return {
        "sourceName": source_name,
        "sourceUrl": url,
        "cycleYear": CYCLE,
        "lastVerified": VERIFIED,
        "snippet": snippet,
    }


def _citation(name: str) -> Citation:
    return cast(Citation, _CITATIONS[name])


UC_APPLY = _citation("UC_APPLY")
UC_TRANSFER = _citation("UC_TRANSFER")
CAL_GETC = _citation("CAL_GETC")
TAG = _citation("TAG")
ASSIST = _citation("ASSIST")
F1 = _citation("F1")
COMMON_APP = _citation("COMMON_APP")
TOEFL = _citation("TOEFL")
CSU_APPLY = _citation("CSU_APPLY")

ENTRY_TERMS: tuple[str, ...] = tuple(_PLAN["entryTerms"])

MAJORS: list[MajorRecord] = [cast(MajorRecord, item) for item in _PLAN["majors"]]

_YAML_SCHOOLS: list[SchoolRecord] = [
    cast(SchoolRecord, record["applicationPlan"])
    for record in ordered_universities("planSchools")
]

_YAML_COLLEGES: list[CollegeRecord] = [
    cast(CollegeRecord, record["applicationPlan"])
    for record in ordered_colleges("planColleges")
]


def list_schools() -> list[SchoolRecord]:
    return [cast(SchoolRecord, item) for item in gold_list("plan_schools", _YAML_SCHOOLS)]


def list_colleges() -> list[CollegeRecord]:
    return [cast(CollegeRecord, item) for item in gold_list("plan_colleges", _YAML_COLLEGES)]


SCHOOLS = _YAML_SCHOOLS
COMMUNITY_COLLEGES = _YAML_COLLEGES


def school_by_id(school_id: str) -> SchoolRecord | None:
    return next((item for item in list_schools() if item["id"] == school_id), None)


def college_by_id(college_id: str) -> CollegeRecord | None:
    return next((item for item in list_colleges() if item["id"] == college_id), None)


def major_by_slug(slug: str) -> MajorRecord | None:
    return next((item for item in MAJORS if item["slug"] == slug), None)


def schools_for_pathway(pathway: Pathway) -> list[SchoolRecord]:
    return [item for item in list_schools() if pathway in item["pathways"]]
