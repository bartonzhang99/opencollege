from typing import Literal

from pydantic import BaseModel, Field

from src.modules.transfer_tracker.dtos.plan import CourseStatus, RequirementPriority, TagStatus, UnitSystem


class LocalizedTextResponse(BaseModel):
    en: str
    zh_hans: str = Field(alias="zh-Hans")

    model_config = {"populate_by_name": True}


class CitationResponse(BaseModel):
    sourceName: str
    sourceUrl: str
    cycleYear: str
    lastVerified: str
    snippet: str


class CourseStatusResponse(BaseModel):
    status: CourseStatus
    grade: str | None = None


class CollegeOptionResponse(BaseModel):
    id: str
    name: LocalizedTextResponse
    city: str
    unit_system: UnitSystem
    citation: CitationResponse


class CampusOptionResponse(BaseModel):
    id: str
    name: LocalizedTextResponse
    kind: Literal["uc", "csu"]
    tag_participates: bool
    citation: CitationResponse


class MajorOptionResponse(BaseModel):
    slug: str
    name: LocalizedTextResponse


class CalGetcAreaMetaResponse(BaseModel):
    id: str
    code: str
    title: LocalizedTextResponse
    semester_units: float
    quarter_units: float
    course_count: int
    counts_toward_eleven: bool
    citation: CitationResponse


class TransferTrackerOptionsResponse(BaseModel):
    community_colleges: list[CollegeOptionResponse]
    majors: list[MajorOptionResponse]
    campuses: list[CampusOptionResponse]
    cal_getc_areas: list[CalGetcAreaMetaResponse]
    citations: list[CitationResponse]


class ArticulatedCourseResponse(BaseModel):
    code: str
    title: LocalizedTextResponse
    units: float


class MajorPrepItemResponse(BaseModel):
    id: str
    title: LocalizedTextResponse
    priority: RequirementPriority
    courses: list[ArticulatedCourseResponse]
    status: CourseStatus
    grade: str | None
    citation: CitationResponse


class CalGetcAreaResponse(BaseModel):
    id: str
    code: str
    title: LocalizedTextResponse
    semester_units: float
    quarter_units: float
    status: CourseStatus
    counts_toward_eleven: bool
    citation: CitationResponse


class TagReasonResponse(BaseModel):
    code: str
    message: LocalizedTextResponse


class TagEvaluationResponse(BaseModel):
    campus_id: str
    campus_name: LocalizedTextResponse
    status: TagStatus
    gpa_floor: float | None
    reasons: list[TagReasonResponse]
    citation: CitationResponse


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
    citations: list[CitationResponse]
