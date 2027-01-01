"""Canonical seeded CA CC → UC/CSU articulation, Cal-GETC, and TAG catalog.

Course articulations are curated by hand. Each citation's agreementStatus says
whether it was matched to an ASSIST agreement. TAG GPA floors and major exclusions
follow the official UC TAG matrix. Confirm every requirement on ASSIST and
the campus admissions page before applying.
"""

from __future__ import annotations

from typing import Literal, TypedDict, cast

from src.data.gold_cache import gold_list, gold_map
from src.data.loader import (
    load_community_colleges,
    load_shared,
    load_universities,
    ordered_colleges,
    ordered_universities,
)
from src.shared.citation import CatalogCitation
from src.shared.localized import CatalogText
from src.shared.major import MajorRecord, find_major

UnitSystem = Literal["semester", "quarter"]
CampusKind = Literal["uc", "csu"]
RequirementPriority = Literal["required", "strongly_recommended"]
CourseStatus = Literal["not_started", "in_progress", "completed"]
TagStatus = Literal["eligible", "on_track", "at_risk", "not_eligible", "not_offered"]

_TRANSFER = load_shared("transfer-citations.json")
CYCLE = str(_TRANSFER["cycleYear"])
VERIFIED = str(_TRANSFER["lastVerified"])
ASSIST_URL = str(_TRANSFER["urls"]["ASSIST_URL"])
CAL_GETC_URL = str(_TRANSFER["urls"]["CAL_GETC_URL"])
TAG_URL = str(_TRANSFER["urls"]["TAG_URL"])
TAG_MATRIX_URL = str(_TRANSFER["urls"]["TAG_MATRIX_URL"])
UC_TRANSFER_URL = str(_TRANSFER["urls"]["UC_TRANSFER_URL"])


class CollegeRecord(TypedDict):
    id: str
    name: CatalogText
    city: str
    unit_system: UnitSystem
    citation: CatalogCitation


class CampusRecord(TypedDict):
    id: str
    name: CatalogText
    kind: CampusKind
    tag_participates: bool
    citation: CatalogCitation


class ArticulatedCourse(TypedDict):
    code: str
    title: CatalogText
    units: float


class MajorPrepRequirement(TypedDict):
    id: str
    title: CatalogText
    priority: RequirementPriority
    courses: list[ArticulatedCourse]
    target_school_ids: list[str]
    citation: CatalogCitation


class CalGetcArea(TypedDict):
    id: str
    code: str
    title: CatalogText
    semester_units: float
    quarter_units: float
    course_count: int
    counts_toward_eleven: bool
    citation: CatalogCitation


class TagCampusRule(TypedDict):
    campus_id: str
    participates: bool
    default_gpa_floor: float | None
    major_gpa_floors: dict[str, float]
    excluded_majors: list[str]
    exclusion_notes: dict[str, CatalogText]
    citation: CatalogCitation


def _citation(name: str) -> CatalogCitation:
    return cast(CatalogCitation, _TRANSFER["citations"][name])


ASSIST = _citation("ASSIST")
CAL_GETC = _citation("CAL_GETC")
TAG = _citation("TAG")
TAG_MATRIX = _citation("TAG_MATRIX")
UC_TRANSFER = _citation("UC_TRANSFER")

DEFAULT_CC_ID = str(_TRANSFER["defaults"]["DEFAULT_CC_ID"])
DEFAULT_MAJOR_SLUG = str(_TRANSFER["defaults"]["DEFAULT_MAJOR_SLUG"])
DEFAULT_TARGET_SCHOOL_IDS = list(_TRANSFER["defaults"]["DEFAULT_TARGET_SCHOOL_IDS"])

_YAML_COLLEGES: list[CollegeRecord] = [
    cast(CollegeRecord, record["transferTracker"])
    for record in ordered_colleges("transferColleges")
]

_YAML_CAMPUSES: list[CampusRecord] = [
    cast(CampusRecord, record["transferTracker"]["campus"])
    for record in ordered_universities("transferCampuses")
]


def list_colleges() -> list[CollegeRecord]:
    return [cast(CollegeRecord, item) for item in gold_list("transfer_colleges", _YAML_COLLEGES)]


def list_campuses() -> list[CampusRecord]:
    return [cast(CampusRecord, item) for item in gold_list("transfer_campuses", _YAML_CAMPUSES)]


COMMUNITY_COLLEGES = _YAML_COLLEGES
CAMPUSES = _YAML_CAMPUSES

MAJORS: list[MajorRecord] = [cast(MajorRecord, item) for item in _TRANSFER["majors"]]


def course(code: str, en: str, zh: str, units: float) -> ArticulatedCourse:
    return {"code": code, "title": {"en": en, "zh_Hans": zh}, "units": units}


def requirement(
    req_id: str,
    en: str,
    zh: str,
    priority: RequirementPriority,
    courses: list[ArticulatedCourse],
    target_school_ids: list[str] | None = None,
) -> MajorPrepRequirement:
    return {
        "id": req_id,
        "title": {"en": en, "zh_Hans": zh},
        "priority": priority,
        "courses": courses,
        "target_school_ids": target_school_ids or [],
        "citation": ASSIST,
    }


ALL_TARGETS = [campus["id"] for campus in CAMPUSES]
UC_TARGETS = [campus["id"] for campus in CAMPUSES if campus["kind"] == "uc"]

ARTICULATION: dict[tuple[str, str], list[MajorPrepRequirement]] = {}
for college_id, record in load_community_colleges().items():
    articulation = record.get("articulation") or {}
    for major_slug, requirements in articulation.items():
        ARTICULATION[(college_id, major_slug)] = [
            cast(MajorPrepRequirement, item) for item in requirements
        ]

CAL_GETC_AREAS: list[CalGetcArea] = [cast(CalGetcArea, item) for item in _TRANSFER["calGetcAreas"]]

_YAML_TAG_RULES: dict[str, TagCampusRule] = {}
for campus_id, record in load_universities().items():
    transfer = record.get("transferTracker")
    if not transfer:
        continue
    rule = transfer.get("tagRule")
    if rule:
        _YAML_TAG_RULES[campus_id] = cast(TagCampusRule, rule)


def tag_rules() -> dict[str, TagCampusRule]:
    cached = gold_map("tag_rules", {})
    if cached:
        return {key: cast(TagCampusRule, value) for key, value in cached.items()}
    return _YAML_TAG_RULES


TAG_RULES = _YAML_TAG_RULES


def college_by_id(cc_id: str) -> CollegeRecord | None:
    return next((item for item in list_colleges() if item["id"] == cc_id), None)


def campus_by_id(campus_id: str) -> CampusRecord | None:
    return next((item for item in list_campuses() if item["id"] == campus_id), None)


def major_by_slug(slug: str) -> MajorRecord | None:
    return find_major(MAJORS, slug)


def articulation_for(cc_id: str, major_slug: str) -> list[MajorPrepRequirement]:
    cached = gold_map("articulation", {})
    if cached:
        raw = cached.get(f"{cc_id}::{major_slug}") or cached.get((cc_id, major_slug)) or []
        return [cast(MajorPrepRequirement, item) for item in raw]
    return list(ARTICULATION.get((cc_id, major_slug), []))


def semester_units(units: float, unit_system: UnitSystem) -> float:
    if unit_system == "quarter":
        return units * 2.0 / 3.0
    return units


def native_unit_target(unit_system: UnitSystem, semester_target: float) -> float:
    if unit_system == "quarter":
        return semester_target * 1.5
    return semester_target
