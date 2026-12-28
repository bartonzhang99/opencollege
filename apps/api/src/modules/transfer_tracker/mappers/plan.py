from src.modules.transfer_tracker.data.articulation_catalog import Citation, Localized
from src.modules.transfer_tracker.dtos.plan import (
    ArticulatedCourseDto,
    CalGetcAreaProgressDto,
    CitationDto,
    CourseStatus,
    CourseStatusDto,
    HydratedPlanDto,
    LocalizedTextDto,
    MajorPrepItemDto,
    ProgressMetricsDto,
    TagEvaluationDto,
    TagReasonDto,
    TransferPlanDto,
)
from src.modules.transfer_tracker.models.transfer_plan import (
    TransferCalGetcProgressRecord,
    TransferCourseProgressRecord,
    TransferPlanRecord,
)
from src.modules.transfer_tracker.responses.plan import (
    ArticulatedCourseResponse,
    CalGetcAreaResponse,
    CitationResponse,
    CourseStatusResponse,
    HydratedPlanResponse,
    LocalizedTextResponse,
    MajorPrepItemResponse,
    ProgressMetricsResponse,
    TagEvaluationResponse,
    TagReasonResponse,
    TransferTrackerOptionsResponse,
)


def progress_to_dto(status: str, grade: str | None) -> CourseStatusDto:
    return CourseStatusDto(status=as_course_status(status), grade=grade)


def course_progress_to_dtos(rows: list[TransferCourseProgressRecord]) -> dict[str, CourseStatusDto]:
    return {row.requirement_id: progress_to_dto(row.status, row.grade) for row in rows}


def cal_getc_progress_to_dtos(rows: list[TransferCalGetcProgressRecord]) -> dict[str, CourseStatusDto]:
    return {row.area_id: progress_to_dto(row.status, row.grade) for row in rows}


def as_course_status(value: str) -> CourseStatus:
    if value in {"not_started", "in_progress", "completed"}:
        return value  # type: ignore[return-value]
    return "not_started"


def localized_from_catalog(value: Localized) -> LocalizedTextDto:
    return LocalizedTextDto(en=value["en"], zh_hans=value["zh_Hans"])


def citation_from_catalog(value: Citation) -> CitationDto:
    return CitationDto(
        source_name=value["sourceName"],
        source_url=value["sourceUrl"],
        cycle_year=value["cycleYear"],
        last_verified=value["lastVerified"],
        snippet=value["snippet"],
    )


def to_dto(
    entity: TransferPlanRecord,
    *,
    target_school_ids: list[str],
    course_statuses: dict[str, CourseStatusDto],
    cal_getc_statuses: dict[str, CourseStatusDto],
) -> TransferPlanDto:
    return TransferPlanDto(
        id=entity.id,
        profile_id=entity.profile_id,
        user_id=entity.user_id,
        cc_id=entity.cc_id,
        major_slug=entity.major_slug,
        target_school_ids=list(target_school_ids),
        current_gpa=entity.current_gpa,
        completed_transferable_units=entity.completed_transferable_units,
        english_completed_count=entity.english_completed_count,
        math_completed=entity.math_completed,
        course_statuses=dict(course_statuses),
        cal_getc_statuses=dict(cal_getc_statuses),
        updated_at=entity.updated_at,
    )


def to_entity(dto: TransferPlanDto) -> TransferPlanRecord:
    return TransferPlanRecord(
        id=dto.id,
        profile_id=dto.profile_id,
        user_id=dto.user_id,
        cc_id=dto.cc_id,
        major_slug=dto.major_slug,
        current_gpa=dto.current_gpa,
        completed_transferable_units=dto.completed_transferable_units,
        english_completed_count=dto.english_completed_count,
        math_completed=dto.math_completed,
        updated_at=dto.updated_at,
    )


def localized_to_response(dto: LocalizedTextDto) -> LocalizedTextResponse:
    return LocalizedTextResponse.model_validate({"en": dto.en, "zh-Hans": dto.zh_hans})


def citation_to_response(dto: CitationDto) -> CitationResponse:
    return CitationResponse(
        sourceName=dto.source_name,
        sourceUrl=dto.source_url,
        cycleYear=dto.cycle_year,
        lastVerified=dto.last_verified,
        snippet=dto.snippet,
    )


def status_to_response(dto: CourseStatusDto) -> CourseStatusResponse:
    return CourseStatusResponse(status=dto.status, grade=dto.grade)


def to_response(dto: HydratedPlanDto) -> HydratedPlanResponse:
    return HydratedPlanResponse(
        profile_id=dto.profile_id,
        cc_id=dto.cc_id,
        major_slug=dto.major_slug,
        target_school_ids=dto.target_school_ids,
        current_gpa=dto.current_gpa,
        completed_transferable_units=dto.completed_transferable_units,
        unit_system=dto.unit_system,
        english_completed_count=dto.english_completed_count,
        math_completed=dto.math_completed,
        course_statuses={key: status_to_response(value) for key, value in dto.course_statuses.items()},
        cal_getc_statuses={key: status_to_response(value) for key, value in dto.cal_getc_statuses.items()},
        metrics=ProgressMetricsResponse(
            transferable_units_completed=dto.metrics.transferable_units_completed,
            transferable_units_target=dto.metrics.transferable_units_target,
            transferable_units_target_native=dto.metrics.transferable_units_target_native,
            major_prep_completed=dto.metrics.major_prep_completed,
            major_prep_total=dto.metrics.major_prep_total,
            cal_getc_completed=dto.metrics.cal_getc_completed,
            cal_getc_total=dto.metrics.cal_getc_total,
            cal_getc_lab_completed=dto.metrics.cal_getc_lab_completed,
        ),
        major_prep=[
            MajorPrepItemResponse(
                id=item.id,
                title=localized_to_response(item.title),
                priority=item.priority,
                courses=[
                    ArticulatedCourseResponse(
                        code=course.code,
                        title=localized_to_response(course.title),
                        units=course.units,
                    )
                    for course in item.courses
                ],
                status=item.status,
                grade=item.grade,
                citation=citation_to_response(item.citation),
            )
            for item in dto.major_prep
        ],
        cal_getc=[
            CalGetcAreaResponse(
                id=area.id,
                code=area.code,
                title=localized_to_response(area.title),
                semester_units=area.semester_units,
                quarter_units=area.quarter_units,
                status=area.status,
                counts_toward_eleven=area.counts_toward_eleven,
                citation=citation_to_response(area.citation),
            )
            for area in dto.cal_getc
        ],
        tag_evaluations=[
            TagEvaluationResponse(
                campus_id=item.campus_id,
                campus_name=localized_to_response(item.campus_name),
                status=item.status,
                gpa_floor=item.gpa_floor,
                reasons=[
                    TagReasonResponse(code=reason.code, message=localized_to_response(reason.message))
                    for reason in item.reasons
                ],
                citation=citation_to_response(item.citation),
            )
            for item in dto.tag_evaluations
        ],
        citations=[citation_to_response(item) for item in dto.citations],
    )


def options_to_response(payload: TransferTrackerOptionsResponse) -> TransferTrackerOptionsResponse:
    return payload
