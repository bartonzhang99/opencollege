from typing import Annotated, Literal

from pydantic import BaseModel, Field, HttpUrl

from src.schemas.requests import ApiRequestModel


class LocalizedText(BaseModel):
    en: str
    zh_hans: str = Field(alias="zh-Hans")

    model_config = {"populate_by_name": True}


class SourceCitation(BaseModel):
    sourceName: str
    sourceUrl: str
    cycleYear: str
    lastVerified: str
    snippet: str


class InstitutionSummary(BaseModel):
    id: str
    slug: str
    name: LocalizedText
    kind: Literal["university", "community_college"]
    city: str
    state: str
    tracks: list[Literal["undergrad", "cc_transfer"]]
    tagParticipates: bool


class Deadline(BaseModel):
    plan: Literal["EA", "ED", "REA", "RD", "UC"]
    date: str
    citation: SourceCitation


class Requirement(BaseModel):
    id: str
    title: LocalizedText
    detail: LocalizedText
    citation: SourceCitation


class CourseRequirement(BaseModel):
    code: str
    title: LocalizedText
    units: float
    area: str
    citation: SourceCitation


class TransferPathway(BaseModel):
    id: str
    collegeId: str
    universityId: str
    majorId: str
    tagEligible: bool
    minTransferGpa: float
    competitiveMajorGpa: float
    requiredCourses: list[CourseRequirement]
    citation: SourceCitation


class InstitutionDetail(InstitutionSummary):
    overview: LocalizedText
    internationalTuitionUsd: float | None
    aidNote: LocalizedText
    deadlines: list[Deadline]
    requirements: list[Requirement]
    visaChecklist: list[Requirement]
    pathways: list[TransferPathway]
    citations: list[SourceCitation]


class ExplorerResponse(BaseModel):
    institutions: list[InstitutionSummary]
    pathways: list[TransferPathway]


class EnglishNone(ApiRequestModel):
    kind: Literal["none"]


class EnglishToefl(ApiRequestModel):
    kind: Literal["toefl"]
    score: float = Field(ge=0, le=120)


class EnglishIelts(ApiRequestModel):
    kind: Literal["ielts"]
    score: float = Field(ge=0, le=9)


class EnglishDuolingo(ApiRequestModel):
    kind: Literal["duolingo"]
    score: float = Field(ge=10, le=160)


EnglishProficiency = Annotated[
    EnglishNone | EnglishToefl | EnglishIelts | EnglishDuolingo,
    Field(discriminator="kind"),
]


class UndergradProfile(ApiRequestModel):
    track: Literal["undergrad"]
    currentGrade: Literal[9, 10, 11, 12]
    gpa: float = Field(ge=0, le=4.5)
    intendedMajor: str
    english: EnglishProficiency
    annualBudgetUsd: float = Field(ge=0)
    targetSchoolIds: list[str]


class CcTransferProfile(ApiRequestModel):
    track: Literal["cc_transfer"]
    collegeId: str
    gpa: float = Field(ge=0, le=4.0)
    majorGpa: float = Field(ge=0, le=4.0)
    completedUnits: float = Field(ge=0, le=120)
    completedCourseCodes: list[str]
    intendedMajor: str
    targetSchoolIds: list[str]


StudentProfile = Annotated[
    UndergradProfile | CcTransferProfile,
    Field(discriminator="track"),
]


class SemesterPlan(BaseModel):
    id: str
    label: LocalizedText
    term: str
    items: list[LocalizedText]


class EligibilityFinding(BaseModel):
    id: str
    status: Literal["met", "gap", "watch"]
    title: LocalizedText
    detail: LocalizedText
    citation: SourceCitation


class SchoolFit(BaseModel):
    institutionId: str
    band: Literal["reach", "target", "safety"]
    rationale: LocalizedText


class Roadmap(BaseModel):
    track: Literal["undergrad", "cc_transfer"]
    headline: LocalizedText
    semesters: list[SemesterPlan]
    findings: list[EligibilityFinding]
    fits: list[SchoolFit]
    citations: list[SourceCitation]


class PricingPlan(BaseModel):
    id: Literal["free", "monthly", "cycle"]
    name: LocalizedText
    priceUsd: float
    cadence: Literal["forever", "month", "year"]
    summary: LocalizedText


class PricingResponse(BaseModel):
    plans: list[PricingPlan]


class KbSourceStatus(BaseModel):
    id: str
    name: str
    url: str
    cycleYear: str
    lastFetchedAt: str | None
    contentHash: str | None
    diffStatus: Literal["unchanged", "changed", "new", "error"]
    confidence: float | None
    publishState: Literal["published", "review", "rejected"]


class KbStatusResponse(BaseModel):
    sources: list[KbSourceStatus]
    lastRunAt: str | None


class CounselorRequest(ApiRequestModel):
    message: str = Field(min_length=1, max_length=4000)
    locale: Literal["en", "zh-Hans"]
    profile: StudentProfile | None = None


class CounselorResponse(BaseModel):
    answer: str
    mode: Literal["llm", "grounded"]
    citations: list[SourceCitation]


class Major(BaseModel):
    id: str
    name: LocalizedText


class MajorsResponse(BaseModel):
    majors: list[Major]


class HealthResponse(BaseModel):
    status: Literal["ok", "error"]
    database: str
