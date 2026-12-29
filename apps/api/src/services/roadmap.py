from src.data.citations import F1, STANFORD, TAG, UC_APPLY, UC_TRANSFER
from src.schemas.api import (
    CcTransferProfile,
    EligibilityFinding,
    InstitutionDetail,
    Roadmap,
    SchoolFit,
    SemesterPlan,
    TransferPathway,
    UndergradProfile,
)
from src.services.transfer_eligibility import TransferEligibilityService
from src.shared.citation import SourceCitation
from src.shared.localized import localized


class RoadmapService:
    def __init__(self, eligibility: TransferEligibilityService) -> None:
        self._eligibility = eligibility

    def build_undergrad(
        self,
        profile: UndergradProfile,
        schools: list[InstitutionDetail],
    ) -> Roadmap:
        fits = [self._fit_undergrad(profile, school) for school in schools]
        findings = self._undergrad_findings(profile, schools)
        semesters = self._undergrad_semesters(profile)
        citations = _unique_citations(
            [UC_APPLY, STANFORD, F1] + [cite for school in schools for cite in school.citations]
        )
        return Roadmap(
            track="undergrad",
            headline=localized(
                "A semester plan from today through visa arrival.",
                "从现在到持签证入学的学期计划。",
            ),
            semesters=semesters,
            findings=findings,
            fits=fits,
            citations=citations,
        )

    def build_transfer(
        self,
        profile: CcTransferProfile,
        pathways: list[TransferPathway],
    ) -> Roadmap:
        primary = pathways[0] if pathways else None
        findings = []
        for path in pathways:
            for finding in self._eligibility.audit(profile, path):
                findings.append(
                    finding.model_copy(
                        update={
                            "id": f"{path.universityId}-{finding.id}",
                            "title": localized(
                                f"{path.universityId}: {finding.title.en}",
                                f"{path.universityId}：{finding.title.zh_hans}",
                            ),
                        }
                    )
                )
        fits = [self._fit_transfer(profile, path) for path in pathways]
        semesters = self._transfer_semesters(profile, primary)
        citations = _unique_citations(
            [UC_TRANSFER, TAG] + ([primary.citation] if primary else [])
        )
        return Roadmap(
            track="cc_transfer",
            headline=localized(
                "A term-by-term transfer plan with a major GPA audit.",
                "按学期展开的转学计划，并审核专业 GPA。",
            ),
            semesters=semesters,
            findings=findings,
            fits=fits,
            citations=citations,
        )

    def _fit_undergrad(self, profile: UndergradProfile, school: InstitutionDetail) -> SchoolFit:
        selective = school.id in {"stanford", "mit", "uc-berkeley", "cmu"}
        if profile.gpa >= 3.9 and not selective:
            band = "target"
        elif profile.gpa >= 3.9 and selective:
            band = "reach"
        elif profile.gpa >= 3.7:
            band = "reach" if selective else "target"
        else:
            band = "target" if school.id in {"uc-davis", "nyu", "umich"} else "reach"
        if profile.annualBudgetUsd < (school.internationalTuitionUsd or 0) and school.id not in {"stanford", "mit"}:
            band = "reach" if band == "target" else band
        return SchoolFit(
            institutionId=school.id,
            band=band,  # type: ignore[arg-type]
            rationale=localized(
                f"{school.name.en} is marked {band} from GPA {profile.gpa:.2f} and a ${profile.annualBudgetUsd:,.0f} budget.",
                f"根据 GPA {profile.gpa:.2f} 与预算 ${profile.annualBudgetUsd:,.0f}，{school.name.zh_hans} 被标为{ {'reach':'冲刺','target':'匹配','safety':'保底'}[band] }。",
            ),
        )

    def _fit_transfer(self, profile: CcTransferProfile, pathway: TransferPathway) -> SchoolFit:
        if profile.majorGpa >= pathway.competitiveMajorGpa + 0.1:
            band = "target"
        elif profile.majorGpa >= pathway.competitiveMajorGpa - 0.15:
            band = "reach" if not pathway.tagEligible else "target"
        else:
            band = "reach"
        return SchoolFit(
            institutionId=pathway.universityId,
            band=band,  # type: ignore[arg-type]
            rationale=localized(
                f"Major GPA {profile.majorGpa:.2f} versus a competitive mark near {pathway.competitiveMajorGpa:.2f}.",
                f"专业 GPA {profile.majorGpa:.2f}，该专业竞争水平约 {pathway.competitiveMajorGpa:.2f}。",
            ),
        )

    def _undergrad_findings(
        self,
        profile: UndergradProfile,
        schools: list[InstitutionDetail],
    ) -> list[EligibilityFinding]:
        english_ok = profile.english.kind != "none"
        budget_ok = any(
            (school.internationalTuitionUsd or 0) <= profile.annualBudgetUsd
            or school.id in {"stanford", "mit"}
            for school in schools
        )
        return [
            EligibilityFinding(
                id="gpa",
                status="met" if profile.gpa >= 3.5 else "watch",
                title=localized("GPA for selective review", "顶尖院校成绩"),
                detail=localized(
                    f"You entered GPA {profile.gpa:.2f}. Selective campuses read the full transcript, not GPA alone.",
                    f"你填写的 GPA 为 {profile.gpa:.2f}。顶尖院校会审阅完整成绩单，而不只看 GPA。",
                ),
                citation=UC_APPLY,
            ),
            EligibilityFinding(
                id="english",
                status="met" if english_ok else "gap",
                title=localized("English proficiency", "英语能力"),
                detail=localized(
                    "An English exam score is on file."
                    if english_ok
                    else "Add TOEFL, IELTS, or Duolingo before applications open.",
                    "已记录英语成绩。" if english_ok else "申请开放前请补充托福、雅思或多邻国成绩。",
                ),
                citation=UC_APPLY,
            ),
            EligibilityFinding(
                id="budget",
                status="met" if budget_ok else "watch",
                title=localized("Budget against tuition", "预算与学费"),
                detail=localized(
                    "At least one selected campus fits the budget, or meets full need.",
                    "至少一所目标学校符合预算，或承诺满足全部经济需求。",
                )
                if budget_ok
                else localized(
                    "International tuition on the selected list sits above the budget. Review aid policies.",
                    "所选学校的国际学生学费高于预算。请查看奖助政策。",
                ),
                citation=schools[0].citations[0] if schools else UC_APPLY,
            ),
        ]

    def _undergrad_semesters(self, profile: UndergradProfile) -> list[SemesterPlan]:
        grade = profile.currentGrade
        plans = [
            SemesterPlan(
                id="now",
                label=localized("This term", "本学期"),
                term=f"Grade {grade}",
                items=[
                    localized("Lock the school list into reach, target, and safety.", "把选校分成冲刺、匹配与保底。"),
                    localized("Book TOEFL, IELTS, or Duolingo if you do not have a score.", "若尚无成绩，预约托福、雅思或多邻国。"),
                    localized("Ask two teachers who know your work for recommendations.", "请两位了解你学业的老师写推荐信。"),
                ],
            ),
            SemesterPlan(
                id="summer",
                label=localized("Summer before applications", "申请前的暑假"),
                term="Summer",
                items=[
                    localized("Draft the Common App essay and UC personal insight questions.", "起草 Common App 主文书与 UC 个人洞察问题。"),
                    localized("Build the activity list with hours and outcomes.", "整理活动列表，写明时长与成果。"),
                    localized("Open CSS Profile or campus aid forms if you will request aid.", "如需奖助，准备 CSS Profile 或学校奖助表。"),
                ],
            ),
            SemesterPlan(
                id="fall",
                label=localized("Application fall", "申请季秋季"),
                term="Fall",
                items=[
                    localized("Submit EA, ED, or REA by November 1 where those plans exist.", "如有 EA、ED 或 REA，于 11 月 1 日前提交。"),
                    localized("Submit the UC application by November 30.", "于 11 月 30 日前提交 UC 申请。"),
                    localized("Track official transcripts and counselor reports.", "跟踪正式成绩单与升学顾问报告。"),
                ],
            ),
            SemesterPlan(
                id="spring",
                label=localized("Decision spring", "录取春季"),
                term="Spring",
                items=[
                    localized("Compare aid letters and enrollment deposits.", "比较奖助信与入学押金。"),
                    localized("Accept one offer, then request Form I-20.", "接受一所录取后申请 I-20。"),
                    localized("Pay SEVIS, complete DS-160, and book the visa interview.", "缴纳 SEVIS、填写 DS-160 并预约签证面谈。"),
                ],
            ),
        ]
        if grade <= 10:
            plans.insert(
                0,
                SemesterPlan(
                    id="early",
                    label=localized("Foundation year", "基础学年"),
                    term=f"Grade {grade}",
                    items=[
                        localized("Keep a full academic load with math through calculus if the major needs it.", "保持完整课业量；若专业需要，数学修到微积分。"),
                        localized("Choose two activities you can sustain for two years.", "选择两项能坚持两年的活动。"),
                    ],
                ),
            )
        return plans

    def _transfer_semesters(
        self,
        profile: CcTransferProfile,
        pathway: TransferPathway | None,
    ) -> list[SemesterPlan]:
        missing = []
        if pathway:
            completed = {code.strip().upper() for code in profile.completedCourseCodes}
            missing = [course.code for course in pathway.requiredCourses if course.code.upper() not in completed]
        first = missing[:3]
        second = missing[3:6]
        rest = missing[6:]
        return [
            SemesterPlan(
                id="term-1",
                label=localized("Next term", "下一学期"),
                term="Term 1",
                items=[
                    localized(
                        "Enroll in: " + (", ".join(first) if first else "Cal-GETC remaining areas"),
                        "选修：" + ("、".join(first) if first else "Cal-GETC 剩余领域"),
                    ),
                    localized("Meet a transfer counselor and request an ASSIST major check.", "约见转学顾问，并按 ASSIST 核对专业课。"),
                ],
            ),
            SemesterPlan(
                id="term-2",
                label=localized("Following term", "再下一学期"),
                term="Term 2",
                items=[
                    localized(
                        "Enroll in: " + (", ".join(second) if second else "remaining Cal-GETC and electives"),
                        "选修：" + ("、".join(second) if second else "剩余 Cal-GETC 与选修课"),
                    ),
                    localized("Keep major GPA at or above the competitive mark for the target UC.", "把专业 GPA 保持在目标 UC 的竞争水平之上。"),
                ],
            ),
            SemesterPlan(
                id="apply",
                label=localized("Application term", "申请学期"),
                term="Fall filing",
                items=[
                    localized("File TAG in September if the campus participates.", "若目标学校参加 TAG，于 9 月提交。"),
                    localized("Submit the UC application in October and November.", "于 10 至 11 月提交 UC 申请。"),
                    localized(
                        "Finish: " + (", ".join(rest) if rest else "any remaining articulated courses"),
                        "完成：" + ("、".join(rest) if rest else "其余对等课程"),
                    ),
                ],
            ),
            SemesterPlan(
                id="transfer",
                label=localized("Transfer term", "转入学期"),
                term="Following fall",
                items=[
                    localized("Send final transcripts and Cal-GETC certification.", "寄送最终成绩单与 Cal-GETC 认证。"),
                    localized("Complete the F-1 transfer or new I-20 steps with the UC international office.", "与 UC 国际学生办公室完成 F-1 转校或新 I-20 手续。"),
                ],
            ),
        ]


def _unique_citations(citations: list[SourceCitation]) -> list[SourceCitation]:
    seen: dict[str, SourceCitation] = {}
    for citation in citations:
        seen[citation.sourceUrl] = citation
    return list(seen.values())
