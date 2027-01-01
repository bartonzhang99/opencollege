import json
from typing import Any

from src.modules.transfer_tracker.dtos.plan import (
    CourseStatus,
    CourseStatusDto,
    HydratedPlanDto,
    RequirementKind,
    TransferPlanDto,
)
from src.modules.transfer_tracker.models.transfer_plan import (
    TransferPlanRecord,
    TransferPlanRequirementRecord,
    TransferPlanSchoolRecord,
)
from src.modules.transfer_tracker.responses.plan import (
    ArticulatedCourseResponse,
    CalGetcAreaResponse,
    CourseStatusResponse,
    HydratedPlanResponse,
    MajorPrepItemResponse,
    ProgressMetricsResponse,
    TagEvaluationResponse,
    TagReasonResponse,
    TransferTrackerOptionsResponse,
)
from src.shared.citation import citation_to_response
from src.shared.localized import localized_to_response


def as_course_status(value: str) -> CourseStatus:
    if value in {"not_started", "in_progress", "completed"}:
        return value  # type: ignore[return-value]
    return "not_started"


def _statuses(entity: TransferPlanRecord, kind: RequirementKind) -> dict[str, CourseStatusDto]:
    return {
        row.requirement_key: CourseStatusDto(status=as_course_status(row.status), grade=row.grade)
        for row in entity.requirements
        if row.kind == kind
    }


def _requirement_rows(
    kind: RequirementKind, statuses: dict[str, CourseStatusDto]
) -> list[TransferPlanRequirementRecord]:
    return [
        TransferPlanRequirementRecord(
            kind=kind, requirement_key=key, status=item.status, grade=item.grade or None
        )
        for key, item in statuses.items()
    ]


def to_dto(entity: TransferPlanRecord) -> TransferPlanDto:
    return TransferPlanDto(
        id=entity.id,
        profile_id=entity.profile_id,
        user_id=entity.user_id,
        cc_id=entity.cc_id,
        major_slug=entity.major_slug,
        target_school_ids=[row.school_id for row in entity.schools],
        current_gpa=entity.current_gpa,
        completed_transferable_units=entity.completed_transferable_units,
        english_completed_count=entity.english_completed_count,
        math_completed=entity.math_completed,
        course_statuses=_statuses(entity, "major_prep"),
        cal_getc_statuses=_statuses(entity, "cal_getc"),
        updated_at=entity.updated_at,
    )


def _status_map_json(statuses: dict[str, CourseStatusDto]) -> str:
    payload: dict[str, dict[str, Any]] = {}
    for key, item in statuses.items():
        entry: dict[str, Any] = {"status": item.status}
        if item.grade:
            entry["grade"] = item.grade
        payload[key] = entry
    return json.dumps(payload)


def to_entity(dto: TransferPlanDto) -> TransferPlanRecord:
    return TransferPlanRecord(
        id=dto.id,
        profile_id=dto.profile_id,
        user_id=dto.user_id,
        cc_id=dto.cc_id,
        major_slug=dto.major_slug,
        target_school_ids_json=json.dumps(dto.target_school_ids),
        current_gpa=dto.current_gpa,
        completed_transferable_units=dto.completed_transferable_units,
        english_completed_count=dto.english_completed_count,
        math_completed=dto.math_completed,
        course_statuses_json=_status_map_json(dto.course_statuses),
        cal_getc_statuses_json=_status_map_json(dto.cal_getc_statuses),
        schools=[
            TransferPlanSchoolRecord(school_id=school_id, sort_order=index)
            for index, school_id in enumerate(dto.target_school_ids)
        ],
        requirements=[
            *_requirement_rows("major_prep", dto.course_statuses),
            *_requirement_rows("cal_getc", dto.cal_getc_statuses),
        ],
        updated_at=dto.updated_at,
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
