from dataclasses import replace

from src.models.ids import new_uuid, utcnow
from src.modules.transfer_tracker.data.articulation_catalog import (
    CAL_GETC,
    CAL_GETC_AREAS,
    DEFAULT_CC_ID,
    DEFAULT_MAJOR_SLUG,
    DEFAULT_TARGET_SCHOOL_IDS,
    MAJORS,
    TAG,
    UC_TRANSFER,
    articulation_for,
    campus_by_id,
    college_by_id,
    list_campuses,
    list_colleges,
    major_by_slug,
    native_unit_target,
    semester_units,
    tag_rules,
)
from src.modules.transfer_tracker.dtos.plan import (
    ArticulatedCourseDto,
    CalGetcAreaProgressDto,
    CourseStatus,
    CourseStatusDto,
    HydratedPlanDto,
    MajorPrepItemDto,
    ProgressMetricsDto,
    TagEvaluationDto,
    TagReasonDto,
    TagStatus,
    TransferPlanDefaultsDto,
    TransferPlanDto,
)
from src.modules.transfer_tracker.errors import TransferTrackerError
from src.modules.transfer_tracker.repository import TransferPlanRepository
from src.modules.transfer_tracker.requests.progress import SaveTransferProgressRequest
from src.modules.transfer_tracker.responses.plan import (
    CalGetcAreaMetaResponse,
    CampusOptionResponse,
    CollegeOptionResponse,
    TransferTrackerOptionsResponse,
)
from src.shared.citation import citation_from_catalog, citation_to_response
from src.shared.localized import LocalizedTextDto, localized_from_catalog, localized_to_response
from src.shared.major import MajorOption

STATUS_CYCLE: dict[CourseStatus, CourseStatus] = {
    "not_started": "in_progress",
    "in_progress": "completed",
    "completed": "not_started",
}

FILING_SEMESTER_UNITS = 30.0
TRANSFER_SEMESTER_UNITS = 60.0
CAL_GETC_COURSE_TOTAL = 11


def _reason(code: str, en: str, zh: str) -> TagReasonDto:
    return TagReasonDto(code=code, message=LocalizedTextDto(en=en, zh_hans=zh))


class TransferTrackerService:
    def __init__(self, plans: TransferPlanRepository) -> None:
        self._plans = plans

    def list_transfer_tracker_options(self) -> TransferTrackerOptionsResponse:
        return TransferTrackerOptionsResponse(
            community_colleges=[
                CollegeOptionResponse(
                    id=college["id"],
                    name=localized_to_response(localized_from_catalog(college["name"])),
                    city=college["city"],
                    unit_system=college["unit_system"],
                    citation=citation_to_response(citation_from_catalog(college["citation"])),
                )
                for college in list_colleges()
            ],
            majors=[
                MajorOption(
                    slug=major["slug"],
                    name=localized_to_response(localized_from_catalog(major["name"])),
                )
                for major in MAJORS
            ],
            campuses=[
                CampusOptionResponse(
                    id=campus["id"],
                    name=localized_to_response(localized_from_catalog(campus["name"])),
                    kind=campus["kind"],
                    tag_participates=campus["tag_participates"],
                    citation=citation_to_response(citation_from_catalog(campus["citation"])),
                )
                for campus in list_campuses()
            ],
            cal_getc_areas=[
                CalGetcAreaMetaResponse(
                    id=area["id"],
                    code=area["code"],
                    title=localized_to_response(localized_from_catalog(area["title"])),
                    semester_units=area["semester_units"],
                    quarter_units=area["quarter_units"],
                    course_count=area["course_count"],
                    counts_toward_eleven=area["counts_toward_eleven"],
                    citation=citation_to_response(citation_from_catalog(area["citation"])),
                )
                for area in CAL_GETC_AREAS
            ],
            citations=[
                citation_to_response(citation_from_catalog(item))
                for item in (CAL_GETC, TAG, UC_TRANSFER)
            ],
        )

    async def find_plan_by_profile_id(self, profile_id: str) -> TransferPlanDto | None:
        return await self._plans.find_by_profile_id(profile_id)

    async def find_plan_by_user_id(self, user_id: str) -> TransferPlanDto | None:
        return await self._plans.find_by_user_id(user_id)

    def validate_selection(
        self,
        *,
        cc_id: str,
        major_slug: str,
        target_school_ids: list[str],
    ) -> None:
        if college_by_id(cc_id) is None:
            raise TransferTrackerError(400, "Unknown community college")
        if major_by_slug(major_slug) is None:
            raise TransferTrackerError(400, "Unknown major")
        if not target_school_ids:
            raise TransferTrackerError(400, "Select at least one target campus")
        unknown = [campus_id for campus_id in target_school_ids if campus_by_id(campus_id) is None]
        if unknown:
            raise TransferTrackerError(400, "Unknown target campus")

    def default_plan_fields(self) -> TransferPlanDefaultsDto:
        return TransferPlanDefaultsDto(
            cc_id=DEFAULT_CC_ID,
            major_slug=DEFAULT_MAJOR_SLUG,
            target_school_ids=list(DEFAULT_TARGET_SCHOOL_IDS),
        )

    async def load_hydrated_plan(self, profile_id: str) -> HydratedPlanDto | None:
        saved = await self.find_plan_by_profile_id(profile_id)
        return self.hydrate_saved_plan(saved) if saved is not None else None

    def hydrate_saved_plan(self, saved: TransferPlanDto) -> HydratedPlanDto:
        return self.hydrate_plan(
            profile_id=saved.profile_id,
            cc_id=saved.cc_id,
            major_slug=saved.major_slug,
            target_school_ids=saved.target_school_ids,
            current_gpa=saved.current_gpa,
            completed_transferable_units=saved.completed_transferable_units,
            english_completed_count=saved.english_completed_count,
            math_completed=saved.math_completed,
            course_statuses=saved.course_statuses,
            cal_getc_statuses=saved.cal_getc_statuses,
        )

    def hydrate_plan(
        self,
        *,
        profile_id: str | None,
        cc_id: str,
        major_slug: str,
        target_school_ids: list[str],
        current_gpa: float,
        completed_transferable_units: float,
        english_completed_count: int,
        math_completed: bool,
        course_statuses: dict[str, CourseStatusDto],
        cal_getc_statuses: dict[str, CourseStatusDto],
    ) -> HydratedPlanDto:
        self.validate_selection(cc_id=cc_id, major_slug=major_slug, target_school_ids=target_school_ids)
        college = college_by_id(cc_id)
        assert college is not None
        derived_english, derived_math = self._derive_english_math(cal_getc_statuses)
        english_count = max(english_completed_count, derived_english)
        math_done = math_completed or derived_math

        major_prep = self._hydrate_major_prep(cc_id, major_slug, course_statuses)
        cal_getc = self._hydrate_cal_getc(cal_getc_statuses)
        required_prep = [item for item in major_prep if item.priority == "required"]
        metrics = ProgressMetricsDto(
            transferable_units_completed=completed_transferable_units,
            transferable_units_target=TRANSFER_SEMESTER_UNITS,
            transferable_units_target_native=native_unit_target(college["unit_system"], TRANSFER_SEMESTER_UNITS),
            major_prep_completed=sum(1 for item in required_prep if item.status == "completed"),
            major_prep_total=len(required_prep),
            cal_getc_completed=sum(
                1 for area in cal_getc if area.counts_toward_eleven and area.status == "completed"
            ),
            cal_getc_total=CAL_GETC_COURSE_TOTAL,
            cal_getc_lab_completed=any(area.id == "5C" and area.status == "completed" for area in cal_getc),
        )
        tag_evaluations = [
            self.evaluate_uc_tag_eligibility(
                campus_id=campus_id,
                major_slug=major_slug,
                current_gpa=current_gpa,
                completed_transferable_units=completed_transferable_units,
                unit_system=college["unit_system"],
                english_completed_count=english_count,
                math_completed=math_done,
                major_prep_completed=metrics.major_prep_completed,
                major_prep_total=metrics.major_prep_total,
            )
            for campus_id in target_school_ids
        ]
        return HydratedPlanDto(
            profile_id=profile_id,
            cc_id=cc_id,
            major_slug=major_slug,
            target_school_ids=target_school_ids,
            current_gpa=current_gpa,
            completed_transferable_units=completed_transferable_units,
            unit_system=college["unit_system"],
            english_completed_count=english_count,
            math_completed=math_done,
            course_statuses=course_statuses,
            cal_getc_statuses=cal_getc_statuses,
            metrics=metrics,
            major_prep=major_prep,
            cal_getc=cal_getc,
            tag_evaluations=tag_evaluations,
            citations=[
                citation_from_catalog(college["citation"]),
                citation_from_catalog(CAL_GETC),
                citation_from_catalog(TAG),
                citation_from_catalog(UC_TRANSFER),
            ],
        )

    def evaluate_uc_tag_eligibility(
        self,
        *,
        campus_id: str,
        major_slug: str,
        current_gpa: float,
        completed_transferable_units: float,
        unit_system: str,
        english_completed_count: int,
        math_completed: bool,
        major_prep_completed: int,
        major_prep_total: int,
    ) -> TagEvaluationDto:
        campus = campus_by_id(campus_id)
        if campus is None:
            raise TransferTrackerError(400, "Unknown target campus")
        rule = tag_rules().get(campus_id)
        citation = citation_from_catalog(rule["citation"] if rule else TAG)
        campus_name = localized_from_catalog(campus["name"])

        reasons: list[TagReasonDto]
        if campus["kind"] == "csu" or rule is None or not rule["participates"]:
            if campus["kind"] == "csu":
                reasons = [
                    _reason(
                        "tag_csu_not_applicable",
                        f"{campus['name']['en']} is a CSU campus. UC TAG does not apply; use ASSIST and the CSU application.",
                        f"{campus['name']['zh_Hans']}属于加州州立大学。UC TAG 不适用，请查阅 ASSIST 并使用 CSU 申请。",
                    )
                ]
            else:
                reasons = [
                    _reason(
                        "tag_not_offered",
                        f"{campus['name']['en']} does not participate in TAG. Apply in the regular UC transfer filing period.",
                        f"{campus['name']['zh_Hans']} 不参加 TAG。请在常规 UC 转学申请期内递交。",
                    )
                ]
            return TagEvaluationDto(
                campus_id=campus_id,
                campus_name=campus_name,
                status="not_offered",
                gpa_floor=None,
                reasons=reasons,
                citation=citation,
            )

        reasons = []
        status: TagStatus = "eligible"
        gpa_floor = rule["major_gpa_floors"].get(major_slug, rule["default_gpa_floor"])

        if major_slug in rule["excluded_majors"]:
            note = rule["exclusion_notes"].get(major_slug)
            reasons.append(
                TagReasonDto(
                    code="tag_major_excluded",
                    message=localized_from_catalog(note)
                    if note
                    else LocalizedTextDto(
                        en=f"{campus['name']['en']} does not offer TAG for this major.",
                        zh_hans=f"{campus['name']['zh_Hans']} 该专业不提供 TAG。",
                    ),
                )
            )
            return TagEvaluationDto(
                campus_id=campus_id,
                campus_name=campus_name,
                status="not_eligible",
                gpa_floor=gpa_floor,
                reasons=reasons,
                citation=citation,
            )

        native_units = completed_transferable_units
        semester_completed = semester_units(native_units, "quarter" if unit_system == "quarter" else "semester")
        filing_native = native_unit_target("quarter" if unit_system == "quarter" else "semester", FILING_SEMESTER_UNITS)
        transfer_native = native_unit_target("quarter" if unit_system == "quarter" else "semester", TRANSFER_SEMESTER_UNITS)

        if gpa_floor is not None and current_gpa + 1e-9 < gpa_floor:
            gap = round(gpa_floor - current_gpa, 2)
            reasons.append(
                _reason(
                    "tag_gpa_below_floor",
                    f"GPA {current_gpa:.2f} is below the {gpa_floor:.2f} TAG floor for this campus and major ({gap:.2f} short).",
                    f"GPA {current_gpa:.2f} 低于该校该专业 TAG 最低要求 {gpa_floor:.2f}（还差 {gap:.2f}）。",
                )
            )
            status = "not_eligible" if current_gpa < gpa_floor - 0.2 else "at_risk"

        if semester_completed + 1e-9 < FILING_SEMESTER_UNITS:
            reasons.append(
                _reason(
                    "tag_units_below_filing",
                    f"TAG filing needs {filing_native:.0f} {'quarter' if unit_system == 'quarter' else 'semester'} UC-transferable units. You reported {native_units:.0f}.",
                    f"TAG 申请需要 {filing_native:.0f} 个{'季度' if unit_system == 'quarter' else '学期'} UC 可转学分。你目前填写了 {native_units:.0f}。",
                )
            )
            if status == "eligible":
                status = "at_risk"

        if english_completed_count < 1 or not math_completed:
            reasons.append(
                _reason(
                    "tag_english_math_incomplete",
                    "TAG requires the first UC-transferable English composition course and a UC-transferable math course by the end of the fall term before transfer.",
                    "TAG 要求在转学前一年秋季结束前完成第一门 UC 可转英文写作课和一门 UC 可转数学课。",
                )
            )
            if status == "eligible":
                status = "at_risk"

        if english_completed_count < 2:
            reasons.append(
                _reason(
                    "tag_second_english_pending",
                    "The second UC-transferable English composition course must be finished by the spring before transfer.",
                    "第二门 UC 可转英文写作课须在转学前的春季完成。",
                )
            )
            if status == "eligible":
                status = "on_track"

        if semester_completed + 1e-9 < TRANSFER_SEMESTER_UNITS:
            reasons.append(
                _reason(
                    "tag_units_below_transfer",
                    f"Complete {transfer_native:.0f} {'quarter' if unit_system == 'quarter' else 'semester'} UC-transferable units by the spring before transfer. You reported {native_units:.0f}.",
                    f"转学前春季须完成 {transfer_native:.0f} 个{'季度' if unit_system == 'quarter' else '学期'} UC 可转学分。你目前填写了 {native_units:.0f}。",
                )
            )
            if status == "eligible":
                status = "on_track"

        if major_prep_total > 0 and major_prep_completed < major_prep_total:
            reasons.append(
                _reason(
                    "tag_major_prep_incomplete",
                    f"Required major preparation is {major_prep_completed} of {major_prep_total} complete. Confirm campus TAG major-prep on ASSIST.",
                    f"必修专业先修课已完成 {major_prep_completed}/{major_prep_total}。请在 ASSIST 核对该校 TAG 专业先修要求。",
                )
            )
            if status == "eligible":
                status = "on_track"

        if status == "eligible":
            reasons.append(
                _reason(
                    "tag_eligible",
                    f"Current GPA, units, English/math, and required major preparation meet the published TAG screen for {campus['name']['en']}. File TAG in September and confirm on the campus TAG page.",
                    f"当前 GPA、学分、英文/数学与必修专业先修已达到 {campus['name']['zh_Hans']} 公布的 TAG 筛选条件。请于 9 月提交 TAG，并在该校 TAG 页面再次确认。",
                )
            )
        elif not reasons:
            reasons.append(
                _reason(
                    "tag_on_track",
                    "You meet the current TAG GPA floor. Finish remaining units and courses to stay on track.",
                    "你已达到当前 TAG GPA 门槛。请继续完成剩余学分与课程。",
                )
            )
            status = "on_track"

        return TagEvaluationDto(
            campus_id=campus_id,
            campus_name=campus_name,
            status=status,
            gpa_floor=gpa_floor,
            reasons=reasons,
            citation=citation,
        )

    async def save_transfer_progress(
        self,
        *,
        profile_id: str,
        user_id: str | None,
        request: SaveTransferProgressRequest,
    ) -> TransferPlanDto:
        self.validate_selection(
            cc_id=request.cc_id,
            major_slug=request.major_slug,
            target_school_ids=request.target_school_ids,
        )
        course_statuses = {
            key: CourseStatusDto(status=value.status, grade=value.grade)
            for key, value in request.course_statuses.items()
        }
        cal_getc_statuses = {
            key: CourseStatusDto(status=value.status, grade=value.grade)
            for key, value in request.cal_getc_statuses.items()
        }
        derived_english, derived_math = self._derive_english_math(cal_getc_statuses)
        english_count = request.english_completed_count if request.english_completed_count is not None else derived_english
        math_done = request.math_completed if request.math_completed is not None else derived_math
        existing = await self._plans.find_by_profile_id(profile_id)
        now = utcnow()
        dto = TransferPlanDto(
            id=existing.id if existing is not None else new_uuid(),
            profile_id=profile_id,
            user_id=user_id if user_id is not None else (existing.user_id if existing is not None else None),
            cc_id=request.cc_id,
            major_slug=request.major_slug,
            target_school_ids=list(dict.fromkeys(request.target_school_ids)),
            current_gpa=request.current_gpa,
            completed_transferable_units=request.completed_transferable_units,
            english_completed_count=english_count,
            math_completed=math_done,
            course_statuses=course_statuses,
            cal_getc_statuses=cal_getc_statuses,
            updated_at=now,
        )
        if existing is None:
            return await self._plans.insert(dto)
        if existing.user_id is not None and user_id is not None and existing.user_id != user_id:
            raise TransferTrackerError(403, "This transfer plan belongs to another account")
        if existing.user_id is not None and user_id is None:
            raise TransferTrackerError(401, "Sign in to update this saved transfer plan")
        return await self._plans.update(dto)

    async def attach_plan_to_user(self, profile_id: str, user_id: str) -> TransferPlanDto | None:
        existing = await self._plans.find_by_profile_id(profile_id)
        if existing is None:
            return None
        if existing.user_id not in {None, user_id}:
            raise TransferTrackerError(403, "This transfer plan belongs to another account")
        if existing.user_id == user_id:
            return existing
        return await self._plans.update(replace(existing, user_id=user_id))

    def _hydrate_major_prep(
        self,
        cc_id: str,
        major_slug: str,
        course_statuses: dict[str, CourseStatusDto],
    ) -> list[MajorPrepItemDto]:
        items: list[MajorPrepItemDto] = []
        for requirement in articulation_for(cc_id, major_slug):
            stored = course_statuses.get(requirement["id"], CourseStatusDto(status="not_started"))
            items.append(
                MajorPrepItemDto(
                    id=requirement["id"],
                    title=localized_from_catalog(requirement["title"]),
                    priority=requirement["priority"],
                    courses=[
                        ArticulatedCourseDto(
                            code=course["code"],
                            title=localized_from_catalog(course["title"]),
                            units=course["units"],
                        )
                        for course in requirement["courses"]
                    ],
                    status=stored.status,
                    grade=stored.grade,
                    citation=citation_from_catalog(requirement["citation"]),
                )
            )
        return items

    def _hydrate_cal_getc(
        self,
        cal_getc_statuses: dict[str, CourseStatusDto],
    ) -> list[CalGetcAreaProgressDto]:
        areas: list[CalGetcAreaProgressDto] = []
        for area in CAL_GETC_AREAS:
            stored = cal_getc_statuses.get(area["id"], CourseStatusDto(status="not_started"))
            areas.append(
                CalGetcAreaProgressDto(
                    id=area["id"],
                    code=area["code"],
                    title=localized_from_catalog(area["title"]),
                    semester_units=area["semester_units"],
                    quarter_units=area["quarter_units"],
                    status=stored.status,
                    counts_toward_eleven=area["counts_toward_eleven"],
                    citation=citation_from_catalog(area["citation"]),
                )
            )
        return areas

    def _derive_english_math(
        self,
        cal_getc_statuses: dict[str, CourseStatusDto],
    ) -> tuple[int, bool]:
        english = 0
        if cal_getc_statuses.get("1A", CourseStatusDto(status="not_started")).status == "completed":
            english += 1
        if cal_getc_statuses.get("1B", CourseStatusDto(status="not_started")).status == "completed":
            english += 1
        math_done = cal_getc_statuses.get("2", CourseStatusDto(status="not_started")).status == "completed"
        return english, math_done
