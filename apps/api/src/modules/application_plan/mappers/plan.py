import json
from datetime import date

from src.modules.application_plan.data.plan_catalog import Citation, Localized
from src.modules.application_plan.dtos.plan import (
    ApplicationPlanDto,
    ApplicationPlanTaskDto,
    CitationDto,
    CollegeOptionDto,
    HydratedApplicationPlanDto,
    LocalizedTextDto,
    MajorOptionDto,
    Pathway,
    PlanOptionsDto,
    PlanSummaryDto,
    SchoolKind,
    SchoolOptionDto,
    SchoolSummaryDto,
    TaskStatus,
    TimelineGroupDto,
    TimelineGroupKey,
    TransferTrackerLinkDto,
)
from src.modules.application_plan.models.plan import ApplicationPlanRecord, ApplicationPlanTaskRecord
from src.modules.application_plan.responses.plan import (
    ApplicationPlanResponse,
    ApplicationPlanTaskResponse,
    CitationResponse,
    CollegeOptionResponse,
    LocalizedTextResponse,
    MajorOptionResponse,
    PlanOptionsResponse,
    PlanSummaryResponse,
    SchoolOptionResponse,
    SchoolSummaryResponse,
    TimelineGroupResponse,
    TransferTrackerLinkResponse,
)


def as_pathway(value: str) -> Pathway:
    if value in {"direct_undergrad", "ca_cc_transfer"}:
        return value  # type: ignore[return-value]
    return "direct_undergrad"


def as_status(value: str) -> TaskStatus:
    if value in {"todo", "in_progress", "done"}:
        return value  # type: ignore[return-value]
    return "todo"


def as_kind(value: str) -> SchoolKind:
    if value in {"uc", "csu", "private"}:
        return value  # type: ignore[return-value]
    return "private"


def as_timeline_key(value: str) -> TimelineGroupKey:
    allowed = {"summer", "september", "october", "november", "december", "january", "spring", "visa"}
    if value in allowed:
        return value  # type: ignore[return-value]
    return "summer"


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


def _parse_school_ids(raw: str) -> list[str]:
    try:
        payload = json.loads(raw or "[]")
    except json.JSONDecodeError:
        return []
    if not isinstance(payload, list):
        return []
    return [item for item in payload if isinstance(item, str)]


def _parse_citation(raw: str | None) -> CitationDto | None:
    if not raw:
        return None
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    required = ("source_name", "source_url", "cycle_year", "last_verified", "snippet")
    camel = ("sourceName", "sourceUrl", "cycleYear", "lastVerified", "snippet")
    if all(isinstance(payload.get(key), str) for key in required):
        return CitationDto(
            source_name=str(payload["source_name"]),
            source_url=str(payload["source_url"]),
            cycle_year=str(payload["cycle_year"]),
            last_verified=str(payload["last_verified"]),
            snippet=str(payload["snippet"]),
        )
    if all(isinstance(payload.get(key), str) for key in camel):
        return CitationDto(
            source_name=str(payload["sourceName"]),
            source_url=str(payload["sourceUrl"]),
            cycle_year=str(payload["cycleYear"]),
            last_verified=str(payload["lastVerified"]),
            snippet=str(payload["snippet"]),
        )
    return None


def citation_to_json(citation: CitationDto | None) -> str | None:
    if citation is None:
        return None
    return json.dumps(
        {
            "source_name": citation.source_name,
            "source_url": citation.source_url,
            "cycle_year": citation.cycle_year,
            "last_verified": citation.last_verified,
            "snippet": citation.snippet,
        }
    )


def to_dto(entity: ApplicationPlanRecord) -> ApplicationPlanDto:
    return ApplicationPlanDto(
        id=entity.id,
        profile_id=entity.profile_id,
        user_id=entity.user_id,
        pathway=as_pathway(entity.pathway),
        entry_term=entity.entry_term,
        major_slug=entity.major_slug,
        target_school_ids=_parse_school_ids(entity.target_school_ids_json),
        cc_id=entity.cc_id,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


def to_dtos(entities: list[ApplicationPlanRecord]) -> list[ApplicationPlanDto]:
    return [to_dto(entity) for entity in entities]


def to_entity(dto: ApplicationPlanDto) -> ApplicationPlanRecord:
    return ApplicationPlanRecord(
        id=dto.id,
        profile_id=dto.profile_id,
        user_id=dto.user_id,
        pathway=dto.pathway,
        entry_term=dto.entry_term,
        major_slug=dto.major_slug,
        target_school_ids_json=json.dumps(dto.target_school_ids),
        cc_id=dto.cc_id,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def task_to_dto(entity: ApplicationPlanTaskRecord) -> ApplicationPlanTaskDto:
    return ApplicationPlanTaskDto(
        id=entity.id,
        plan_id=entity.plan_id,
        school_id=entity.school_id,
        template_key=entity.template_key,
        title=LocalizedTextDto(en=entity.title_en, zh_hans=entity.title_zh),
        description=LocalizedTextDto(en=entity.description_en, zh_hans=entity.description_zh),
        status=as_status(entity.status),
        due_date=entity.due_date,
        notes=entity.notes or "",
        citation=_parse_citation(entity.citation_json),
        sort_order=entity.sort_order,
        is_custom=entity.is_custom,
        estimated_hours=entity.estimated_hours,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


def tasks_to_dtos(entities: list[ApplicationPlanTaskRecord]) -> list[ApplicationPlanTaskDto]:
    return [task_to_dto(entity) for entity in entities]


def task_to_entity(dto: ApplicationPlanTaskDto) -> ApplicationPlanTaskRecord:
    return ApplicationPlanTaskRecord(
        id=dto.id,
        plan_id=dto.plan_id,
        school_id=dto.school_id,
        template_key=dto.template_key,
        title_en=dto.title.en,
        title_zh=dto.title.zh_hans,
        description_en=dto.description.en,
        description_zh=dto.description.zh_hans,
        status=dto.status,
        due_date=dto.due_date,
        notes=dto.notes,
        citation_json=citation_to_json(dto.citation),
        sort_order=dto.sort_order,
        is_custom=dto.is_custom,
        estimated_hours=dto.estimated_hours,
        created_at=dto.created_at,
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


def _iso(value: date | None) -> str | None:
    return value.isoformat() if value is not None else None


def task_to_response(dto: ApplicationPlanTaskDto) -> ApplicationPlanTaskResponse:
    return ApplicationPlanTaskResponse(
        id=dto.id,
        school_id=dto.school_id,
        template_key=dto.template_key,
        title=localized_to_response(dto.title),
        description=localized_to_response(dto.description),
        status=dto.status,
        due_date=_iso(dto.due_date),
        notes=dto.notes,
        citation=citation_to_response(dto.citation) if dto.citation is not None else None,
        sort_order=dto.sort_order,
        is_custom=dto.is_custom,
        estimated_hours=dto.estimated_hours,
    )


def options_to_response(dto: PlanOptionsDto) -> PlanOptionsResponse:
    return PlanOptionsResponse(
        pathways=list(dto.pathways),
        entry_terms=list(dto.entry_terms),
        majors=[
            MajorOptionResponse(slug=item.slug, name=localized_to_response(item.name))
            for item in dto.majors
        ],
        schools=[
            SchoolOptionResponse(
                id=item.id,
                name=localized_to_response(item.name),
                kind=item.kind,
                tag_participates=item.tag_participates,
                pathways=list(item.pathways),
                citation=citation_to_response(item.citation),
            )
            for item in dto.schools
        ],
        community_colleges=[
            CollegeOptionResponse(
                id=item.id,
                name=localized_to_response(item.name),
                citation=citation_to_response(item.citation),
            )
            for item in dto.community_colleges
        ],
    )


def school_to_response(dto: SchoolSummaryDto) -> SchoolSummaryResponse:
    return SchoolSummaryResponse(
        id=dto.id,
        name=localized_to_response(dto.name),
        kind=dto.kind,
        tag_participates=dto.tag_participates,
        application_deadline=_iso(dto.application_deadline),
        readiness_pct=dto.readiness_pct,
        completed_count=dto.completed_count,
        total_count=dto.total_count,
        pathway_badge=localized_to_response(dto.pathway_badge),
        citation=citation_to_response(dto.citation),
        tasks=[task_to_response(item) for item in dto.tasks],
    )


def timeline_to_response(dto: TimelineGroupDto) -> TimelineGroupResponse:
    return TimelineGroupResponse(
        key=dto.key,
        label=localized_to_response(dto.label),
        completed_count=dto.completed_count,
        total_count=dto.total_count,
        tasks=[task_to_response(item) for item in dto.tasks],
    )


def transfer_link_to_response(dto: TransferTrackerLinkDto) -> TransferTrackerLinkResponse:
    return TransferTrackerLinkResponse(
        present=dto.present,
        href=dto.href,
        cc_id=dto.cc_id,
        major_slug=dto.major_slug,
        transferable_units_completed=dto.transferable_units_completed,
        transferable_units_target=dto.transferable_units_target,
        major_prep_completed=dto.major_prep_completed,
        major_prep_total=dto.major_prep_total,
        cal_getc_completed=dto.cal_getc_completed,
        cal_getc_total=dto.cal_getc_total,
    )


def summary_to_response(dto: PlanSummaryDto) -> PlanSummaryResponse:
    return PlanSummaryResponse(
        overall_readiness_pct=dto.overall_readiness_pct,
        completed_count=dto.completed_count,
        total_count=dto.total_count,
        next_up=[task_to_response(item) for item in dto.next_up],
        timeline_groups=[timeline_to_response(item) for item in dto.timeline_groups],
        schools=[school_to_response(item) for item in dto.schools],
        transfer_tracker=(
            transfer_link_to_response(dto.transfer_tracker) if dto.transfer_tracker is not None else None
        ),
    )


def to_response(dto: HydratedApplicationPlanDto) -> ApplicationPlanResponse:
    return ApplicationPlanResponse(
        has_plan=dto.has_plan,
        profile_id=dto.profile_id,
        pathway=dto.pathway,
        entry_term=dto.entry_term,
        major_slug=dto.major_slug,
        target_school_ids=dto.target_school_ids,
        cc_id=dto.cc_id,
        tasks=[task_to_response(item) for item in dto.tasks],
        summary=summary_to_response(dto.summary) if dto.summary is not None else None,
        options=options_to_response(dto.options),
        citations=[citation_to_response(item) for item in dto.citations],
    )
