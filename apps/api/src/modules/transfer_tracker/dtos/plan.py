from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

CourseStatus = Literal["not_started", "in_progress", "completed"]
TagStatus = Literal["eligible", "on_track", "at_risk", "not_eligible", "not_offered"]
UnitSystem = Literal["semester", "quarter"]
RequirementPriority = Literal["required", "strongly_recommended"]


@dataclass(frozen=True)
class LocalizedTextDto:
    en: str
    zh_hans: str


@dataclass(frozen=True)
class CitationDto:
    source_name: str
    source_url: str
    cycle_year: str
    last_verified: str
    snippet: str


@dataclass(frozen=True)
class CourseStatusDto:
    status: CourseStatus
    grade: str | None = None


@dataclass(frozen=True)
class TransferPlanDto:
    id: str
    profile_id: str
    user_id: str | None
    cc_id: str
    major_slug: str
    target_school_ids: list[str]
    current_gpa: float
    completed_transferable_units: float
    english_completed_count: int
    math_completed: bool
    course_statuses: dict[str, CourseStatusDto]
    cal_getc_statuses: dict[str, CourseStatusDto]
    updated_at: datetime


@dataclass(frozen=True)
class ArticulatedCourseDto:
    code: str
    title: LocalizedTextDto
    units: float


@dataclass(frozen=True)
class MajorPrepItemDto:
    id: str
    title: LocalizedTextDto
    priority: RequirementPriority
    courses: list[ArticulatedCourseDto]
    status: CourseStatus
    grade: str | None
    citation: CitationDto


@dataclass(frozen=True)
class CalGetcAreaProgressDto:
    id: str
    code: str
    title: LocalizedTextDto
    semester_units: float
    quarter_units: float
    status: CourseStatus
    counts_toward_eleven: bool
    citation: CitationDto


@dataclass(frozen=True)
class TagReasonDto:
    code: str
    message: LocalizedTextDto


@dataclass(frozen=True)
class TagEvaluationDto:
    campus_id: str
    campus_name: LocalizedTextDto
    status: TagStatus
    gpa_floor: float | None
    reasons: list[TagReasonDto]
    citation: CitationDto


@dataclass(frozen=True)
class ProgressMetricsDto:
    transferable_units_completed: float
    transferable_units_target: float
    transferable_units_target_native: float
    major_prep_completed: int
    major_prep_total: int
    cal_getc_completed: int
    cal_getc_total: int
    cal_getc_lab_completed: bool


@dataclass(frozen=True)
class TransferPlanDefaultsDto:
    cc_id: str
    major_slug: str
    target_school_ids: list[str]


@dataclass(frozen=True)
class HydratedPlanDto:
    profile_id: str | None
    cc_id: str
    major_slug: str
    target_school_ids: list[str]
    current_gpa: float
    completed_transferable_units: float
    unit_system: UnitSystem
    english_completed_count: int
    math_completed: bool
    course_statuses: dict[str, CourseStatusDto]
    cal_getc_statuses: dict[str, CourseStatusDto]
    metrics: ProgressMetricsDto
    major_prep: list[MajorPrepItemDto]
    cal_getc: list[CalGetcAreaProgressDto]
    tag_evaluations: list[TagEvaluationDto]
    citations: list[CitationDto] = field(default_factory=list)
