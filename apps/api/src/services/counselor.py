import httpx

from src.config import settings
from src.schemas.api import (
    CounselorResponse,
    InstitutionDetail,
    TransferPathway,
)
from src.shared.citation import SourceCitation


class CounselorService:
    async def answer(
        self,
        *,
        message: str,
        locale: str,
        schools: list[InstitutionDetail],
        pathways: list[TransferPathway],
        citations: list[SourceCitation],
    ) -> CounselorResponse:
        grounded = self._grounded_answer(message, locale, schools, pathways, citations)
        if not settings.openai_api_key:
            return grounded
        live = await self._llm_answer(message, locale, grounded)
        return live if live is not None else grounded

    def _grounded_answer(
        self,
        message: str,
        locale: str,
        schools: list[InstitutionDetail],
        pathways: list[TransferPathway],
        citations: list[SourceCitation],
    ) -> CounselorResponse:
        needle = message.casefold()
        zh = locale == "zh-Hans"
        parts: list[str] = []

        if "tag" in needle:
            davis = next((path for path in pathways if path.tagEligible), None)
            if zh:
                parts.append(
                    "UC Berkeley、UCLA 与 UC San Diego 不参加 TAG。UC Davis 参加 TAG。TAG 在 9 月提交，早于 10 至 11 月的 UC 申请。"
                )
            else:
                parts.append(
                    "UC Berkeley, UCLA, and UC San Diego do not participate in TAG. UC Davis does. TAG is filed in September, before the UC application in October and November."
                )
            if davis:
                parts.append(
                    ("示例路径：" if zh else "Example TAG pathway: ")
                    + f"{davis.collegeId} → {davis.universityId} ({davis.majorId})."
                )

        if "cal-getc" in needle or "getc" in needle or "通识" in needle:
            parts.append(
                "Cal-GETC 是加州社区大学转 UC 与 CSU 的统一通识路径。递交申请前请向社区大学确认认证。"
                if zh
                else "Cal-GETC is the singular general education pathway for California community college transfer to UC and CSU. Confirm certification with the college before you apply."
            )

        if "f-1" in needle or "f1" in needle or "visa" in needle or "签证" in needle:
            parts.append(
                "F-1 步骤：录取后领取 I-20，缴纳 SEVIS I-901，填写 DS-160，参加面谈，并在 I-20 开学日前最多 30 天入境。"
                if zh
                else "F-1 steps: receive Form I-20 after you accept, pay the SEVIS I-901 fee, complete DS-160, attend the interview, and enter up to 30 days before the I-20 start date."
            )

        if "stanford" in needle or "斯坦福" in needle:
            parts.append(
                "斯坦福本科可申请 Restrictive Early Action（通常 11 月 1 日）或 Regular Decision（通常 1 月 5 日）。请以招生官网当季日期为准。"
                if zh
                else "Stanford first-year applicants may use Restrictive Early Action, typically November 1, or Regular Decision, typically January 5. Confirm the cycle dates on the admission site."
            )

        for school in schools:
            if school.slug in needle or any(
                token in needle for token in [school.name.en.casefold(), school.city.casefold()]
            ):
                deadline = school.deadlines[0].date if school.deadlines else "see campus page"
                tuition = (
                    f"${school.internationalTuitionUsd:,.0f}"
                    if school.internationalTuitionUsd
                    else ("see college site" if not zh else "见学校官网")
                )
                if zh:
                    parts.append(
                        f"{school.name.zh_hans}：最近截止日期 {deadline}。国际学生学费参考 {tuition}。来源：{school.citations[0].sourceName}。"
                    )
                else:
                    parts.append(
                        f"{school.name.en}: next listed deadline {deadline}. International tuition reference {tuition}. Source: {school.citations[0].sourceName}."
                    )

        if pathways and ("transfer" in needle or "转学" in needle or "assist" in needle or "de anza" in needle or "smc" in needle):
            path = pathways[0]
            courses = ", ".join(course.code for course in path.requiredCourses[:5])
            if zh:
                parts.append(
                    f"路径 {path.collegeId} → {path.universityId}（{path.majorId}）要求专业课包括 {courses}。最低转学 GPA {path.minTransferGpa:.2f}。对等课程以 ASSIST 为准。"
                )
            else:
                parts.append(
                    f"Pathway {path.collegeId} → {path.universityId} ({path.majorId}) lists major courses including {courses}. Minimum transfer GPA {path.minTransferGpa:.2f}. Confirm articulation on ASSIST."
                )

        if not parts:
            if zh:
                names = "、".join(school.name.zh_hans for school in schools[:4])
                parts.append(
                    f"我根据知识库检索了这些学校：{names}。你可以问截止日期、TAG、Cal-GETC、学费或 F-1 清单。每条规则都以官网为准。"
                )
            else:
                names = ", ".join(school.name.en for school in schools[:4])
                parts.append(
                    f"I retrieved these campuses from the knowledge base: {names}. Ask about deadlines, TAG, Cal-GETC, tuition, or the F-1 checklist. Confirm every rule on the official page."
                )

        return CounselorResponse(answer=" ".join(parts), mode="grounded", citations=citations)

    async def _llm_answer(
        self,
        message: str,
        locale: str,
        grounded: CounselorResponse,
    ) -> CounselorResponse | None:
        citations = "\n".join(
            f"- {item.sourceName} ({item.cycleYear}): {item.snippet} {item.sourceUrl}"
            for item in grounded.citations
        )
        payload = {
            "model": settings.openai_model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are OpenCollege, a careful US admissions counselor. "
                        "Answer only from the citations. Keep official requirement names in English. "
                        f"Reply in {'Simplified Chinese' if locale == 'zh-Hans' else 'English'}. "
                        "If a fact is missing, say so.\n"
                        f"Citations:\n{citations}\n"
                        f"Grounded draft:\n{grounded.answer}"
                    ),
                },
                {"role": "user", "content": message},
            ],
            "temperature": 0.2,
        }
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.post(
                    f"{settings.openai_base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                text = data["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, IndexError, TypeError):
            return None
        if not isinstance(text, str) or not text.strip():
            return None
        return CounselorResponse(answer=text.strip(), mode="llm", citations=grounded.citations)
