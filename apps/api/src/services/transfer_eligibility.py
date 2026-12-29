from src.data.citations import CAL_GETC, TAG, UC_TRANSFER
from src.schemas.api import (
    CcTransferProfile,
    EligibilityFinding,
    TransferPathway,
)
from src.shared.localized import localized


class TransferEligibilityService:
    def audit(
        self,
        profile: CcTransferProfile,
        pathway: TransferPathway,
    ) -> list[EligibilityFinding]:
        findings: list[EligibilityFinding] = []
        completed = {code.strip().upper() for code in profile.completedCourseCodes}
        missing = [
            course.code
            for course in pathway.requiredCourses
            if course.code.upper() not in completed
        ]
        findings.append(
            EligibilityFinding(
                id="gpa-floor",
                status="met" if profile.gpa >= pathway.minTransferGpa else "gap",
                title=localized("UC transferable GPA", "UC 可转 GPA"),
                detail=localized(
                    f"Your GPA is {profile.gpa:.2f}. The published floor for this pathway is {pathway.minTransferGpa:.2f}.",
                    f"你的 GPA 为 {profile.gpa:.2f}。该路径公布的最低要求为 {pathway.minTransferGpa:.2f}。",
                ),
                citation=UC_TRANSFER,
            )
        )
        findings.append(
            EligibilityFinding(
                id="major-gpa",
                status="met" if profile.majorGpa >= pathway.competitiveMajorGpa else "watch",
                title=localized("Major GPA", "专业 GPA"),
                detail=localized(
                    f"Your major GPA is {profile.majorGpa:.2f}. Competitive admits for this major often sit near {pathway.competitiveMajorGpa:.2f}.",
                    f"你的专业 GPA 为 {profile.majorGpa:.2f}。该专业录取竞争水平通常接近 {pathway.competitiveMajorGpa:.2f}。",
                ),
                citation=pathway.citation,
            )
        )
        findings.append(
            EligibilityFinding(
                id="units",
                status="met" if profile.completedUnits >= 60 else "gap",
                title=localized("60 transferable units", "60 个可转学分"),
                detail=localized(
                    f"You reported {profile.completedUnits:.0f} UC-transferable units. UC transfer admission requires 60.",
                    f"你填写了 {profile.completedUnits:.0f} 个 UC 可转学分。UC 转学录取要求 60 个。",
                ),
                citation=UC_TRANSFER,
            )
        )
        findings.append(
            EligibilityFinding(
                id="courses",
                status="met" if not missing else "gap",
                title=localized("Major preparation", "专业先修课"),
                detail=localized(
                    "All listed major courses are complete."
                    if not missing
                    else "Still needed: " + ", ".join(missing) + ".",
                    "所列专业课均已完成。" if not missing else "仍需完成：" + "、".join(missing) + "。",
                ),
                citation=pathway.citation,
            )
        )
        findings.append(
            EligibilityFinding(
                id="tag",
                status="met" if pathway.tagEligible and profile.gpa >= 3.2 else ("watch" if pathway.tagEligible else "gap"),
                title=localized("TAG eligibility", "TAG 资格"),
                detail=localized(
                    "This campus and major can use TAG if GPA and major preparation meet the campus TAG matrix."
                    if pathway.tagEligible
                    else "This UC campus does not participate in TAG. Apply in the regular UC transfer filing period.",
                    "若 GPA 与专业课满足该校 TAG 矩阵，此路径可使用 TAG。"
                    if pathway.tagEligible
                    else "该 UC 校区不参加 TAG。请在常规 UC 转学申请期内递交。",
                ),
                citation=TAG,
            )
        )
        findings.append(
            EligibilityFinding(
                id="calgetc",
                status="watch",
                title=localized("Cal-GETC", "Cal-GETC"),
                detail=localized(
                    "Confirm Cal-GETC certification with the community college before the UC application.",
                    "递交 UC 申请前，请向社区大学确认 Cal-GETC 认证。",
                ),
                citation=CAL_GETC,
            )
        )
        return findings
