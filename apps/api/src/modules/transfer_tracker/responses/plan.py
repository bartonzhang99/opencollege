from typing import Literal

from pydantic import BaseModel

from src.modules.transfer_tracker.dtos.plan import CourseStatus, RequirementPriority, TagStatus, UnitSystem
from src.shared.citation import SourceCitation
from src.shared.localized import LocalizedText
from src.shared.major import MajorOption


class CourseStatusResponse(BaseModel):
    status: CourseStatus
    grade: str | None = None


class CollegeOptionResponse(BaseModel):
    id: str
    name: LocalizedText
    city: str
    unit_system: UnitSystem
    citation: SourceCitation


class CampusOptionResponse(BaseModel):
    id: str
    name: LocalizedText
    kind: Literal["uc", "csu"]
    tag_participates: bool
    citation: SourceCitation


class CalGetcAreaMetaResponse(BaseModel):
    id: str
    code: str
    title: LocalizedText
    semester_units: float
    quarter_units: float
    course_count: int
    counts_toward_eleven: bool
    citation: SourceCitation


class TransferTrackerOptionsResponse(BaseModel):
    community_colleges: list[CollegeOptionResponse]
    majors: list[MajorOption]
    campuses: list[CampusOptionResponse]
    cal_getc_areas: list[CalGetcAreaMetaResponse]
    citations: list[SourceCitation]


class ArticulatedCourseResponse(BaseModel):
    code: str
    title: LocalizedText
    units: float


class MajorPrepItemResponse(BaseModel):
    id: str
    title: LocalizedText
    priority: RequirementPriority
    courses: list[ArticulatedCourseResponse]
    status: CourseStatus
    grade: str | None
    citation: SourceCitation


class CalGetcAreaResponse(BaseModel):
    id: str
    code: str
    title: LocalizedText
    semester_units: float
    quarter_units: float
    status: CourseStatus
    counts_toward_eleven: bool
    citation: SourceCitation


class TagReasonResponse(BaseModel):
    code: str
    message: LocalizedText


class TagEvaluationResponse(BaseModel):
    campus_id: str
    campus_name: LocalizedText
    status: TagStatus
    gpa_floor: float | None
    reasons: list[TagReasonResponse]
    citation: SourceCitation


class ProgressMetricsResponse(BaseModel):
    transferable_units_completed: float
    transferable_units_target: float
    transferable_units_target_native: float
    major_prep_completed: int
    major_prep_total: int
    cal_getc_completed: int
    cal_getc_total: int
    cal_getc_lab_completed: bool


class HydratedPlanResponse(BaseModel):
    profile_id: str | None
    cc_id: str
    major_slug: str
    target_school_ids: list[str]
    current_gpa: float
    completed_transferable_units: float
    unit_system: UnitSystem
    english_completed_count: int
    math_completed: bool
    course_statuses: dict[str, CourseStatusResponse]
    cal_getc_statuses: dict[str, CourseStatusResponse]
    metrics: ProgressMetricsResponse
    major_prep: list[MajorPrepItemResponse]
    cal_getc: list[CalGetcAreaResponse]
    tag_evaluations: list[TagEvaluationResponse]
    citations: list[SourceCitation]
