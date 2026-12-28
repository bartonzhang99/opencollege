from dataclasses import replace
from datetime import date

from src.models.ids import new_uuid, utcnow
from src.modules.application_plan.data.plan_catalog import (
    ASSIST,
    CAL_GETC,
    COMMON_APP,
    CSU_APPLY,
    ENTRY_TERMS,
    F1,
    MAJORS,
    list_colleges,
    list_schools,
    TAG,
    TOEFL,
    UC_APPLY,
    UC_TRANSFER,
    college_by_id,
    major_by_slug,
    school_by_id,
    schools_for_pathway,
)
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
    SchoolOptionDto,
    SchoolSummaryDto,
    TaskStatus,
    TimelineGroupDto,
    TimelineGroupKey,
    TransferTrackerLinkDto,
)
from src.modules.application_plan.errors import ApplicationPlanError
from src.modules.application_plan.mappers import plan as plan_mapper
from src.modules.application_plan.repository import ApplicationPlanRepository, ApplicationPlanTaskRepository
from src.modules.application_plan.requests.plan import (
    CreateApplicationPlanTaskRequest,
    SetupApplicationPlanRequest,
    UpdateApplicationPlanTaskRequest,
)
from src.modules.transfer_tracker.dtos.plan import HydratedPlanDto

STATUS_CYCLE: dict[TaskStatus, TaskStatus] = {
    "todo": "in_progress",
    "in_progress": "done",
    "done": "todo",
}

TIMELINE_LABELS: dict[TimelineGroupKey, LocalizedTextDto] = {
    "summer": LocalizedTextDto(en="Summer prep", zh_hans="暑期准备"),
    "september": LocalizedTextDto(en="September · UC TAG", zh_hans="九月 · UC TAG"),
    "october": LocalizedTextDto(en="October", zh_hans="十月"),
    "november": LocalizedTextDto(en="November · UC / CSU / Early", zh_hans="十一月 · UC / CSU / 提前申请"),
    "december": LocalizedTextDto(en="December", zh_hans="十二月"),
    "january": LocalizedTextDto(en="January · Regular Decision", zh_hans="一月 · 常规申请"),
    "spring": LocalizedTextDto(en="Spring decisions", zh_hans="春季录取结果"),
    "visa": LocalizedTextDto(en="I-20 and visa", zh_hans="I-20 与签证"),
}


def _localized(en: str, zh: str) -> LocalizedTextDto:
    return LocalizedTextDto(en=en, zh_hans=zh)


def _entry_year(entry_term: str) -> int:
    try:
        return int(entry_term.split()[-1])
    except (IndexError, ValueError) as error:
        raise ApplicationPlanError(400, "Unknown entry term") from error


def _application_year(entry_term: str) -> int:
    return _entry_year(entry_term) - 1


def _due(year: int, month: int, day: int) -> date:
    return date(year, month, day)


def _readiness(completed: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return round((completed / total) * 100, 1)


class ApplicationPlanService:
    def __init__(
        self,
        plans: ApplicationPlanRepository,
        tasks: ApplicationPlanTaskRepository,
    ) -> None:
        self._plans = plans
        self._tasks = tasks

    def list_plan_options(self) -> PlanOptionsDto:
        return PlanOptionsDto(
            pathways=("direct_undergrad", "ca_cc_transfer"),
            entry_terms=ENTRY_TERMS,
            majors=[
                MajorOptionDto(slug=item["slug"], name=plan_mapper.localized_from_catalog(item["name"]))
                for item in MAJORS
            ],
            schools=[
                SchoolOptionDto(
                    id=item["id"],
                    name=plan_mapper.localized_from_catalog(item["name"]),
                    kind=item["kind"],
                    tag_participates=item["tag_participates"],
                    pathways=tuple(item["pathways"]),
                    citation=plan_mapper.citation_from_catalog(item["citation"]),
                )
                for item in list_schools()
            ],
            community_colleges=[
                CollegeOptionDto(
                    id=item["id"],
                    name=plan_mapper.localized_from_catalog(item["name"]),
                    citation=plan_mapper.citation_from_catalog(item["citation"]),
                )
                for item in list_colleges()
            ],
        )

    def empty_plan(self, profile_id: str | None) -> HydratedApplicationPlanDto:
        return HydratedApplicationPlanDto(
            has_plan=False,
            profile_id=profile_id,
            pathway=None,
            entry_term=None,
            major_slug=None,
            target_school_ids=[],
            cc_id=None,
            tasks=[],
            summary=None,
            options=self.list_plan_options(),
            citations=[],
        )

    async def find_plan_by_profile_id(self, profile_id: str) -> ApplicationPlanDto | None:
        return await self._plans.find_by_profile_id(profile_id)

    async def find_plan_by_user_id(self, user_id: str) -> ApplicationPlanDto | None:
        return await self._plans.find_by_user_id(user_id)

    async def list_tasks(self, plan_id: str) -> list[ApplicationPlanTaskDto]:
        return await self._tasks.list_by_plan_id(plan_id)

    def validate_setup(self, request: SetupApplicationPlanRequest) -> None:
        if request.entry_term not in ENTRY_TERMS:
            raise ApplicationPlanError(400, "Unknown entry term")
        if major_by_slug(request.major_slug) is None:
            raise ApplicationPlanError(400, "Unknown major")
        unique_schools = list(dict.fromkeys(request.target_school_ids))
        if not unique_schools or len(unique_schools) > 5:
            raise ApplicationPlanError(400, "Select 1 to 5 target schools")
        allowed = {item["id"] for item in schools_for_pathway(request.pathway)}
        unknown = [school_id for school_id in unique_schools if school_id not in allowed]
        if unknown:
            raise ApplicationPlanError(400, "Unknown target school for this pathway")
        if request.pathway == "ca_cc_transfer":
            if not request.cc_id:
                raise ApplicationPlanError(400, "A community college is required for CA CC transfer")
            if college_by_id(request.cc_id) is None:
                raise ApplicationPlanError(400, "Unknown community college")
        elif request.cc_id:
            raise ApplicationPlanError(400, "Community college applies only to CA CC transfer")

    async def setup_application_plan(
        self,
        *,
        profile_id: str,
        user_id: str | None,
        request: SetupApplicationPlanRequest,
    ) -> ApplicationPlanDto:
        self.validate_setup(request)
        existing = await self._plans.find_by_profile_id(profile_id)
        previous: list[ApplicationPlanTaskDto] = []
        now = utcnow()
        school_ids = list(dict.fromkeys(request.target_school_ids))
        dto = ApplicationPlanDto(
            id=existing.id if existing is not None else new_uuid(),
            profile_id=profile_id,
            user_id=user_id if user_id is not None else (existing.user_id if existing is not None else None),
            pathway=request.pathway,
            entry_term=request.entry_term,
            major_slug=request.major_slug,
            target_school_ids=school_ids,
            cc_id=request.cc_id if request.pathway == "ca_cc_transfer" else None,
            created_at=existing.created_at if existing is not None else now,
            updated_at=now,
        )
        if existing is None:
            saved = await self._plans.insert(dto)
        else:
            self._assert_plan_writable(existing, user_id)
            previous = await self._tasks.list_by_plan_id(existing.id)
            saved = await self._plans.update(dto)
            await self._tasks.delete_generated_by_plan_id(saved.id)
        generated = self.generate_deadline_backed_tasks(saved)
        if existing is not None:
            generated = self._carry_over_edits(existing, previous, generated)
        await self._tasks.insert_many(generated)
        return saved

    def _carry_over_edits(
        self,
        old_plan: ApplicationPlanDto,
        previous: list[ApplicationPlanTaskDto],
        generated: list[ApplicationPlanTaskDto],
    ) -> list[ApplicationPlanTaskDto]:
        """Keep the student's work on tasks that are still part of the regenerated plan.

        Title and due date follow the new plan unless the student had changed them.
        """
        saved = {task.template_key: task for task in previous if not task.is_custom}
        defaults = {task.template_key: task for task in self.generate_deadline_backed_tasks(old_plan)}
        merged: list[ApplicationPlanTaskDto] = []
        for task in generated:
            old = saved.get(task.template_key)
            if old is None:
                merged.append(task)
                continue
            default = defaults.get(task.template_key, old)
            merged.append(
                replace(
                    task,
                    id=old.id,
                    status=old.status,
                    notes=old.notes,
                    estimated_hours=old.estimated_hours,
                    title=old.title if old.title != default.title else task.title,
                    due_date=old.due_date if old.due_date != default.due_date else task.due_date,
                    created_at=old.created_at,
                )
            )
        return merged

    def generate_deadline_backed_tasks(self, plan: ApplicationPlanDto) -> list[ApplicationPlanTaskDto]:
        now = utcnow()
        app_year = _application_year(plan.entry_term)
        entry_year = _entry_year(plan.entry_term)
        major = major_by_slug(plan.major_slug)
        major_en = major["name"]["en"] if major is not None else plan.major_slug
        major_zh = major["name"]["zh_Hans"] if major is not None else plan.major_slug
        schools = [school_by_id(school_id) for school_id in plan.target_school_ids]
        resolved = [item for item in schools if item is not None]
        has_uc = any(item["kind"] == "uc" for item in resolved)
        has_csu = any(item["kind"] == "csu" for item in resolved)
        has_common_app = any(item["uses_common_app"] for item in resolved)
        has_tag = plan.pathway == "ca_cc_transfer" and any(item["tag_participates"] for item in resolved)

        drafts: list[ApplicationPlanTaskDto] = []
        order = 0

        def add(
            *,
            template_key: str,
            title: LocalizedTextDto,
            description: LocalizedTextDto,
            due: date | None,
            citation: CitationDto | None,
            school_id: str | None = None,
        ) -> None:
            nonlocal order
            drafts.append(
                ApplicationPlanTaskDto(
                    id=new_uuid(),
                    plan_id=plan.id,
                    school_id=school_id,
                    template_key=template_key,
                    title=title,
                    description=description,
                    status="todo",
                    due_date=due,
                    notes="",
                    citation=citation,
                    sort_order=order,
                    is_custom=False,
                    estimated_hours=None,
                    created_at=now,
                    updated_at=now,
                )
            )
            order += 1

        add(
            template_key="english-test",
            title=_localized("Take TOEFL, IELTS, or Duolingo", "参加 TOEFL、IELTS 或 Duolingo"),
            description=_localized(
                "International applicants document English proficiency with an accepted exam or qualifying coursework.",
                "国际申请者须通过认可的考试或合格课程证明英语能力。",
            ),
            due=_due(app_year, 8, 15),
            citation=plan_mapper.citation_from_catalog(TOEFL),
        )
        add(
            template_key="transcripts",
            title=_localized("Request official transcripts", "申请官方成绩单"),
            description=_localized(
                "Ask every high school or college you attended to send official transcripts before application deadlines.",
                "请所有就读过的高中或大学在申请截止前寄出官方成绩单。",
            ),
            due=_due(app_year, 10, 1),
            citation=plan_mapper.citation_from_catalog(UC_APPLY if plan.pathway == "direct_undergrad" else UC_TRANSFER),
        )

        if plan.pathway == "direct_undergrad":
            if has_uc:
                add(
                    template_key="uc-piqs",
                    title=_localized("Draft four UC Personal Insight Questions", "起草四篇 UC 个人洞察问题"),
                    description=_localized(
                        "The UC application includes four personal insight questions of 350 words each.",
                        "UC 申请包含四篇个人洞察问题，每篇 350 词。",
                    ),
                    due=_due(app_year, 11, 15),
                    citation=plan_mapper.citation_from_catalog(UC_APPLY),
                )
            if has_common_app:
                add(
                    template_key="common-app-essay",
                    title=_localized("Draft the Common Application essay", "起草 Common App 主文书"),
                    description=_localized(
                        "Private and many out-of-state universities receive the Common Application essay with Regular Decision.",
                        "私立及许多外州大学通过 Common App 收取主文书，常规申请截止日期多在一月。",
                    ),
                    due=_due(app_year, 10, 15),
                    citation=plan_mapper.citation_from_catalog(COMMON_APP),
                )
            add(
                template_key="recommendations",
                title=_localized("Ask teachers for recommendation letters", "请老师撰写推荐信"),
                description=_localized(
                    "Give recommenders the school list and deadlines at least four weeks before the first due date.",
                    "至少在第一个截止日期前四周，把学校名单与截止日期交给推荐人。",
                ),
                due=_due(app_year, 10, 1),
                citation=plan_mapper.citation_from_catalog(COMMON_APP if has_common_app else UC_APPLY),
            )
        else:
            add(
                template_key="assist-review",
                title=_localized(
                    f"Confirm {major_en} articulation on ASSIST",
                    f"在 ASSIST 核对{major_zh}课程对应",
                ),
                description=_localized(
                    "ASSIST is the official source for California community college to UC and CSU major preparation.",
                    "ASSIST 是加州社区大学对接 UC 与 CSU 专业先修的官方来源。",
                ),
                due=_due(app_year, 8, 31),
                citation=plan_mapper.citation_from_catalog(ASSIST),
            )
            add(
                template_key="cal-getc",
                title=_localized("Finish Cal-GETC general education", "完成 Cal-GETC 通识教育"),
                description=_localized(
                    "Cal-GETC is the unified general education pattern for UC and CSU transfer. Confirm remaining areas on the official Cal-GETC page.",
                    "Cal-GETC 是 UC 与 CSU 转学的统一通识路径。请在官方 Cal-GETC 页面核对其余领域。",
                ),
                due=_due(entry_year, 5, 31),
                citation=plan_mapper.citation_from_catalog(CAL_GETC),
            )
            add(
                template_key="major-prep",
                title=_localized(
                    f"Complete {major_en} major preparation",
                    f"完成{major_zh}专业先修课",
                ),
                description=_localized(
                    "Finish required major preparation before transfer and confirm campus rules on ASSIST.",
                    "转学前完成必修专业先修课，并在 ASSIST 核对该校规则。",
                ),
                due=_due(entry_year, 5, 15),
                citation=plan_mapper.citation_from_catalog(ASSIST),
            )
            add(
                template_key="transfer-units",
                title=_localized("Reach 60 semester units of transferable credit", "完成 60 个可转学期学分"),
                description=_localized(
                    "UC transfer admission requires at least 60 semester units, or 90 quarter units, of UC-transferable credit.",
                    "UC 转学录取要求至少 60 个学期学分或 90 个季度学分的 UC 可转学分。",
                ),
                due=_due(entry_year, 5, 31),
                citation=plan_mapper.citation_from_catalog(UC_TRANSFER),
            )
            if has_uc:
                add(
                    template_key="uc-transfer-piqs",
                    title=_localized("Draft UC transfer personal insight questions", "起草 UC 转学个人陈述"),
                    description=_localized(
                        "UC transfer applicants answer personal insight questions on the UC application.",
                        "UC 转学申请者需在 UC 申请中回答个人洞察问题。",
                    ),
                    due=_due(app_year, 11, 15),
                    citation=plan_mapper.citation_from_catalog(UC_TRANSFER),
                )
            if has_tag:
                add(
                    template_key="uc-tag",
                    title=_localized("File UC TAG by September 30", "在 9 月 30 日前提交 UC TAG"),
                    description=_localized(
                        "TAG is filed in September, before the UC application in October and November. UC Berkeley, UCLA, and UC San Diego do not participate.",
                        "TAG 于 9 月提交，早于 10 至 11 月的 UC 申请。伯克利、UCLA 与 UC San Diego 不参加 TAG。",
                    ),
                    due=_due(app_year, 9, 30),
                    citation=plan_mapper.citation_from_catalog(TAG),
                )

        for school in resolved:
            school_en = school["name"]["en"]
            school_zh = school["name"]["zh_Hans"]
            citation = plan_mapper.citation_from_catalog(school["citation"])
            if plan.pathway == "ca_cc_transfer" and school["kind"] == "uc" and school["tag_participates"]:
                add(
                    template_key=f"tag-{school['id']}",
                    title=_localized(f"Submit TAG for {school_en}", f"提交 {school_zh} TAG"),
                    description=_localized(
                        f"File the Transfer Admission Guarantee for {school_en} in September and confirm the campus TAG page.",
                        f"于 9 月提交 {school_zh} 的 TAG，并在该校 TAG 页面再次确认。",
                    ),
                    due=_due(app_year, 9, 30),
                    citation=plan_mapper.citation_from_catalog(TAG),
                    school_id=school["id"],
                )
            if school["uses_uc_app"]:
                citation_uc = plan_mapper.citation_from_catalog(
                    UC_TRANSFER if plan.pathway == "ca_cc_transfer" else UC_APPLY
                )
                add(
                    template_key=f"apply-{school['id']}",
                    title=_localized(
                        f"Submit the UC application for {school_en}",
                        f"为 {school_zh} 提交 UC 申请",
                    ),
                    description=_localized(
                        f"The UC application for {school_en} is due November 30 of the filing year.",
                        f"{school_zh} 的 UC 申请须在申请年 11 月 30 日前提交。",
                    ),
                    due=_due(app_year, school["regular_month"], school["regular_day"]),
                    citation=citation_uc,
                    school_id=school["id"],
                )
            elif school["kind"] == "csu":
                add(
                    template_key=f"apply-{school['id']}",
                    title=_localized(
                        f"Submit Cal State Apply for {school_en}",
                        f"为 {school_zh} 提交 Cal State Apply",
                    ),
                    description=_localized(
                        f"{school_en} receives transfer applications through Cal State Apply.",
                        f"{school_zh} 通过 Cal State Apply 接收转学申请。",
                    ),
                    due=_due(app_year, school["regular_month"], school["regular_day"]),
                    citation=plan_mapper.citation_from_catalog(CSU_APPLY),
                    school_id=school["id"],
                )
            else:
                if school["early_plan"] and school["early_month"] and school["early_day"]:
                    add(
                        template_key=f"early-{school['id']}",
                        title=_localized(
                            f"Submit {school['early_plan']} for {school_en}",
                            f"为 {school_zh} 提交 {school['early_plan']}",
                        ),
                        description=_localized(
                            f"{school_en} lists {school['early_plan']} on November 1 of the application year.",
                            f"{school_zh} 的 {school['early_plan']} 截止日期为申请年 11 月 1 日。",
                        ),
                        due=_due(app_year, school["early_month"], school["early_day"]),
                        citation=citation,
                        school_id=school["id"],
                    )
                add(
                    template_key=f"rd-{school['id']}",
                    title=_localized(
                        f"Submit Regular Decision for {school_en}",
                        f"为 {school_zh} 提交常规申请",
                    ),
                    description=_localized(
                        f"{school_en} Regular Decision is due in January or February of the entry year. Confirm the date on the campus page.",
                        f"{school_zh} 常规申请截止日期在入学年一月或二月。请在学校官网再次确认。",
                    ),
                    due=_due(entry_year, school["regular_month"], school["regular_day"]),
                    citation=citation,
                    school_id=school["id"],
                )
            if plan.pathway == "ca_cc_transfer":
                add(
                    template_key=f"assist-{school['id']}",
                    title=_localized(
                        f"Review {school_en} articulation on ASSIST",
                        f"在 ASSIST 查阅 {school_zh} 课程对应",
                    ),
                    description=_localized(
                        f"Confirm {major_en} major preparation for {school_en} on ASSIST before you apply.",
                        f"申请前请在 ASSIST 确认 {school_zh} 的{major_zh}专业先修对应。",
                    ),
                    due=_due(app_year, 8, 20),
                    citation=plan_mapper.citation_from_catalog(ASSIST),
                    school_id=school["id"],
                )

        add(
            template_key="financial-docs",
            title=_localized("Prepare financial documents for Form I-20", "准备 I-20 所需资金证明"),
            description=_localized(
                "After admission, schools issue Form I-20 once you show funding for tuition and living costs.",
                "录取后，学校在你出示学费与生活费资金证明后签发 I-20。",
            ),
            due=_due(entry_year, 4, 15),
            citation=plan_mapper.citation_from_catalog(F1),
        )
        add(
            template_key="i20",
            title=_localized("Receive Form I-20", "领取 I-20 表"),
            description=_localized(
                "The school issues Form I-20 after you accept admission and show funding.",
                "学校在你接受录取并出示资金证明后签发 I-20。",
            ),
            due=_due(entry_year, 5, 1),
            citation=plan_mapper.citation_from_catalog(F1),
        )
        add(
            template_key="visa",
            title=_localized("Pay SEVIS and attend the F-1 visa interview", "缴纳 SEVIS 费用并参加 F-1 签证面谈"),
            description=_localized(
                "Pay the I-901 SEVIS fee, complete DS-160, and attend the visa interview with the I-20 and financial documents.",
                "缴纳 I-901 SEVIS 费用，填写 DS-160，并携带 I-20 与资金证明参加签证面谈。",
            ),
            due=_due(entry_year, 6, 15),
            citation=plan_mapper.citation_from_catalog(F1),
        )
        return drafts

    async def hydrate_application_plan(
        self,
        plan: ApplicationPlanDto,
        *,
        transfer_plan: HydratedPlanDto | None = None,
    ) -> HydratedApplicationPlanDto:
        tasks = await self._tasks.list_by_plan_id(plan.id)
        summary = self._build_summary(plan, tasks, transfer_plan)
        citations = self._collect_citations(plan, tasks)
        return HydratedApplicationPlanDto(
            has_plan=True,
            profile_id=plan.profile_id,
            pathway=plan.pathway,
            entry_term=plan.entry_term,
            major_slug=plan.major_slug,
            target_school_ids=plan.target_school_ids,
            cc_id=plan.cc_id,
            tasks=tasks,
            summary=summary,
            options=self.list_plan_options(),
            citations=citations,
        )

    async def attach_plan_to_user(self, profile_id: str, user_id: str) -> ApplicationPlanDto | None:
        existing = await self._plans.find_by_profile_id(profile_id)
        if existing is None:
            return None
        if existing.user_id not in {None, user_id}:
            raise ApplicationPlanError(403, "This application plan belongs to another account")
        if existing.user_id == user_id:
            return existing
        return await self._plans.update(replace(existing, user_id=user_id, updated_at=utcnow()))

    async def update_plan_task(
        self,
        *,
        plan: ApplicationPlanDto,
        task_id: str,
        user_id: str | None,
        request: UpdateApplicationPlanTaskRequest,
    ) -> ApplicationPlanTaskDto:
        self._assert_plan_writable(plan, user_id)
        task = await self._require_task(plan.id, task_id)
        title = task.title
        if request.title is not None:
            title = LocalizedTextDto(en=request.title, zh_hans=request.title)
        updated = replace(
            task,
            status=request.status if request.status is not None else task.status,
            title=title,
            due_date=request.due_date if request.due_date is not None else task.due_date,
            notes=request.notes if request.notes is not None else task.notes,
            estimated_hours=(
                request.estimated_hours if request.estimated_hours is not None else task.estimated_hours
            ),
            updated_at=utcnow(),
        )
        return await self._tasks.update(updated)

    async def add_custom_task(
        self,
        *,
        plan: ApplicationPlanDto,
        user_id: str | None,
        request: CreateApplicationPlanTaskRequest,
    ) -> ApplicationPlanTaskDto:
        self._assert_plan_writable(plan, user_id)
        if request.school_id and request.school_id not in plan.target_school_ids:
            raise ApplicationPlanError(400, "Custom tasks can only attach to a target school on this plan")
        existing = await self._tasks.list_by_plan_id(plan.id)
        now = utcnow()
        title = LocalizedTextDto(en=request.title, zh_hans=request.title)
        notes = request.notes.strip() if request.notes else ""
        dto = ApplicationPlanTaskDto(
            id=new_uuid(),
            plan_id=plan.id,
            school_id=request.school_id,
            template_key=None,
            title=title,
            description=LocalizedTextDto(en=notes or request.title, zh_hans=notes or request.title),
            status="todo",
            due_date=request.due_date,
            notes=notes,
            citation=None,
            sort_order=len(existing) + 1,
            is_custom=True,
            estimated_hours=request.estimated_hours,
            created_at=now,
            updated_at=now,
        )
        return await self._tasks.insert(dto)

    async def delete_plan_task(
        self,
        *,
        plan: ApplicationPlanDto,
        task_id: str,
        user_id: str | None,
    ) -> None:
        self._assert_plan_writable(plan, user_id)
        await self._require_task(plan.id, task_id)
        await self._tasks.delete_by_id(task_id)

    def _assert_plan_writable(self, plan: ApplicationPlanDto, user_id: str | None) -> None:
        if plan.user_id is not None and user_id is not None and plan.user_id != user_id:
            raise ApplicationPlanError(403, "This application plan belongs to another account")
        if plan.user_id is not None and user_id is None:
            raise ApplicationPlanError(401, "Sign in to update this saved application plan")

    async def _require_task(self, plan_id: str, task_id: str) -> ApplicationPlanTaskDto:
        task = await self._tasks.find_by_id(task_id)
        if task is None or task.plan_id != plan_id:
            raise ApplicationPlanError(404, "Task not found")
        return task

    def _build_summary(
        self,
        plan: ApplicationPlanDto,
        tasks: list[ApplicationPlanTaskDto],
        transfer_plan: HydratedPlanDto | None,
    ) -> PlanSummaryDto:
        completed = sum(1 for task in tasks if task.status == "done")
        shared = [task for task in tasks if task.school_id is None]
        schools: list[SchoolSummaryDto] = []
        for school_id in plan.target_school_ids:
            school = school_by_id(school_id)
            if school is None:
                continue
            school_tasks = [task for task in tasks if task.school_id == school_id]
            counted = school_tasks + shared
            school_done = sum(1 for task in counted if task.status == "done")
            deadline = self._school_deadline(plan, school_id)
            schools.append(
                SchoolSummaryDto(
                    id=school_id,
                    name=plan_mapper.localized_from_catalog(school["name"]),
                    kind=school["kind"],
                    tag_participates=school["tag_participates"],
                    application_deadline=deadline,
                    readiness_pct=_readiness(school_done, len(counted)),
                    completed_count=school_done,
                    total_count=len(counted),
                    pathway_badge=self._pathway_badge(plan, school["kind"], school["tag_participates"]),
                    citation=plan_mapper.citation_from_catalog(school["citation"]),
                    tasks=school_tasks,
                )
            )
        next_up = self._next_up_tasks(tasks)
        transfer_link = None
        if plan.pathway == "ca_cc_transfer":
            if transfer_plan is not None:
                transfer_link = TransferTrackerLinkDto(
                    present=True,
                    href="/transfer",
                    cc_id=transfer_plan.cc_id,
                    major_slug=transfer_plan.major_slug,
                    transferable_units_completed=transfer_plan.metrics.transferable_units_completed,
                    transferable_units_target=transfer_plan.metrics.transferable_units_target,
                    major_prep_completed=transfer_plan.metrics.major_prep_completed,
                    major_prep_total=transfer_plan.metrics.major_prep_total,
                    cal_getc_completed=transfer_plan.metrics.cal_getc_completed,
                    cal_getc_total=transfer_plan.metrics.cal_getc_total,
                )
            else:
                transfer_link = TransferTrackerLinkDto(present=False, href="/transfer")
        return PlanSummaryDto(
            overall_readiness_pct=_readiness(completed, len(tasks)),
            completed_count=completed,
            total_count=len(tasks),
            next_up=next_up,
            timeline_groups=self._timeline_groups(tasks),
            schools=schools,
            transfer_tracker=transfer_link,
        )

    def _next_up_tasks(self, tasks: list[ApplicationPlanTaskDto]) -> list[ApplicationPlanTaskDto]:
        open_tasks = [task for task in tasks if task.status != "done"]
        open_tasks.sort(
            key=lambda task: (
                0 if task.status == "in_progress" else 1,
                task.due_date or date.max,
                task.sort_order,
            )
        )
        return open_tasks[:5]

    def _timeline_groups(self, tasks: list[ApplicationPlanTaskDto]) -> list[TimelineGroupDto]:
        buckets: dict[TimelineGroupKey, list[ApplicationPlanTaskDto]] = {
            key: [] for key in TIMELINE_LABELS
        }
        for task in tasks:
            buckets[self._timeline_key(task)].append(task)
        groups: list[TimelineGroupDto] = []
        for key, label in TIMELINE_LABELS.items():
            grouped = buckets[key]
            if not grouped:
                continue
            grouped.sort(key=lambda task: (task.due_date or date.max, task.sort_order))
            done = sum(1 for task in grouped if task.status == "done")
            groups.append(
                TimelineGroupDto(
                    key=key,
                    label=label,
                    completed_count=done,
                    total_count=len(grouped),
                    tasks=grouped,
                )
            )
        return groups

    def _timeline_key(self, task: ApplicationPlanTaskDto) -> TimelineGroupKey:
        if task.template_key in {"financial-docs", "i20", "visa"}:
            return "visa"
        due = task.due_date
        if due is None:
            return "summer"
        if due.month in {6, 7, 8}:
            return "summer"
        if due.month == 9:
            return "september"
        if due.month == 10:
            return "october"
        if due.month == 11:
            return "november"
        if due.month == 12:
            return "december"
        if due.month == 1:
            return "january"
        return "spring"

    def _school_deadline(self, plan: ApplicationPlanDto, school_id: str) -> date | None:
        school = school_by_id(school_id)
        if school is None:
            return None
        app_year = _application_year(plan.entry_term)
        entry_year = _entry_year(plan.entry_term)
        if school["kind"] in {"uc", "csu"}:
            return _due(app_year, school["regular_month"], school["regular_day"])
        return _due(entry_year, school["regular_month"], school["regular_day"])

    def _pathway_badge(self, plan: ApplicationPlanDto, kind: str, tag: bool) -> LocalizedTextDto:
        if plan.pathway == "ca_cc_transfer" and tag:
            return _localized("UC TAG campus", "UC TAG 院校")
        if plan.pathway == "ca_cc_transfer" and kind == "csu":
            return _localized("CSU transfer", "CSU 转学")
        if plan.pathway == "ca_cc_transfer":
            return _localized("UC transfer", "UC 转学")
        if kind == "uc":
            return _localized("UC application", "UC 申请")
        return _localized("First-year application", "本科申请")

    def _collect_citations(
        self,
        plan: ApplicationPlanDto,
        tasks: list[ApplicationPlanTaskDto],
    ) -> list[CitationDto]:
        seen: set[str] = set()
        citations: list[CitationDto] = []
        for task in tasks:
            if task.citation is None or task.citation.source_url in seen:
                continue
            seen.add(task.citation.source_url)
            citations.append(task.citation)
        for school_id in plan.target_school_ids:
            school = school_by_id(school_id)
            if school is None:
                continue
            citation = plan_mapper.citation_from_catalog(school["citation"])
            if citation.source_url in seen:
                continue
            seen.add(citation.source_url)
            citations.append(citation)
        return citations
