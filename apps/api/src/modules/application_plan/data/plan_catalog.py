"""Deadline-backed school, major, and citation catalog for My Plan setup."""

from __future__ import annotations

from typing import Literal, TypedDict

from src.modules.application_plan.dtos.plan import Pathway, SchoolKind

CYCLE = "Fall 2028"
VERIFIED = "2026-12-15"


class Localized(TypedDict):
    en: str
    zh_Hans: str


class Citation(TypedDict):
    sourceName: str
    sourceUrl: str
    cycleYear: str
    lastVerified: str
    snippet: str


class SchoolRecord(TypedDict):
    id: str
    name: Localized
    kind: SchoolKind
    tag_participates: bool
    pathways: list[Pathway]
    citation: Citation
    early_plan: Literal["EA", "ED", "REA"] | None
    early_month: int | None
    early_day: int | None
    regular_month: int
    regular_day: int
    uses_common_app: bool
    uses_uc_app: bool


class CollegeRecord(TypedDict):
    id: str
    name: Localized
    citation: Citation


class MajorRecord(TypedDict):
    slug: str
    name: Localized


def L(en: str, zh: str) -> Localized:
    return {"en": en, "zh_Hans": zh}


def cite(source_name: str, url: str, snippet: str) -> Citation:
    return {
        "sourceName": source_name,
        "sourceUrl": url,
        "cycleYear": CYCLE,
        "lastVerified": VERIFIED,
        "snippet": snippet,
    }


UC_APPLY = cite(
    "University of California Admissions",
    "https://admission.universityofcalifornia.edu/how-to-apply/applying-as-a-freshman/",
    "The University of California application for fall admission is submitted in October and November.",
)
UC_TRANSFER = cite(
    "University of California Transfer Admissions",
    "https://admission.universityofcalifornia.edu/admission-requirements/transfer-requirements/",
    "California community college students apply to the University of California during the fall filing period.",
)
CAL_GETC = cite(
    "UC Cal-GETC",
    "https://admission.universityofcalifornia.edu/admission-requirements/transfer-requirements/preparing-to-transfer/general-education-igetc/cal-getc/",
    "Cal-GETC is the unified general education pathway for California community college transfer to UC and CSU.",
)
TAG = cite(
    "UC Transfer Admission Guarantee",
    "https://admission.universityofcalifornia.edu/admission-requirements/transfer-requirements/uc-transfer-programs/transfer-admission-guarantee-tag.html",
    "TAG is filed in September at participating UC campuses. UC Berkeley, UCLA, and UC San Diego do not participate.",
)
ASSIST = cite(
    "ASSIST.org",
    "https://assist.org/",
    "ASSIST is the official repository of articulation agreements between California community colleges and UC or CSU.",
)
F1 = cite(
    "Study in the States",
    "https://studyinthestates.dhs.gov/students/get-started/international-students",
    "F-1 students need a Form I-20, a SEVIS fee payment, and a visa interview before travel.",
)
COMMON_APP = cite(
    "Common Application",
    "https://www.commonapp.org/",
    "Many private universities receive first-year applications through the Common Application.",
)
TOEFL = cite(
    "ETS TOEFL",
    "https://www.ets.org/toefl.html",
    "International applicants use TOEFL iBT or another accepted exam to document English proficiency.",
)
CSU_APPLY = cite(
    "Cal State Apply",
    "https://www.calstate.edu/apply",
    "California State University campuses receive applications through Cal State Apply.",
)

ENTRY_TERMS: tuple[str, ...] = ("Fall 2027", "Fall 2028")

MAJORS: list[MajorRecord] = [
    {"slug": "computer-science", "name": L("Computer Science", "计算机科学")},
    {"slug": "data-science", "name": L("Data Science", "数据科学")},
    {"slug": "economics", "name": L("Economics", "经济学")},
    {"slug": "electrical-engineering", "name": L("Electrical Engineering", "电气工程")},
    {"slug": "mechanical-engineering", "name": L("Mechanical Engineering", "机械工程")},
]


def _uc(
    school_id: str,
    name_en: str,
    name_zh: str,
    tag: bool,
    citation: Citation,
) -> SchoolRecord:
    return {
        "id": school_id,
        "name": L(name_en, name_zh),
        "kind": "uc",
        "tag_participates": tag,
        "pathways": ["direct_undergrad", "ca_cc_transfer"],
        "citation": citation,
        "early_plan": None,
        "early_month": None,
        "early_day": None,
        "regular_month": 11,
        "regular_day": 30,
        "uses_common_app": False,
        "uses_uc_app": True,
    }


def _private(
    school_id: str,
    name_en: str,
    name_zh: str,
    citation: Citation,
    early_plan: Literal["EA", "ED", "REA"],
    regular_month: int,
    regular_day: int,
) -> SchoolRecord:
    return {
        "id": school_id,
        "name": L(name_en, name_zh),
        "kind": "private",
        "tag_participates": False,
        "pathways": ["direct_undergrad"],
        "citation": citation,
        "early_plan": early_plan,
        "early_month": 11,
        "early_day": 1,
        "regular_month": regular_month,
        "regular_day": regular_day,
        "uses_common_app": True,
        "uses_uc_app": False,
    }


def _csu(school_id: str, name_en: str, name_zh: str, citation: Citation) -> SchoolRecord:
    return {
        "id": school_id,
        "name": L(name_en, name_zh),
        "kind": "csu",
        "tag_participates": False,
        "pathways": ["ca_cc_transfer"],
        "citation": citation,
        "early_plan": None,
        "early_month": None,
        "early_day": None,
        "regular_month": 11,
        "regular_day": 30,
        "uses_common_app": False,
        "uses_uc_app": False,
    }


SCHOOLS: list[SchoolRecord] = [
    _uc(
        "uc-berkeley",
        "UC Berkeley",
        "加州大学伯克利分校",
        False,
        cite(
            "UC Berkeley Office of Undergraduate Admissions",
            "https://admissions.berkeley.edu/apply-to-berkeley/",
            "First-year and transfer applicants apply to UC Berkeley through the University of California application.",
        ),
    ),
    _uc(
        "ucla",
        "UCLA",
        "加州大学洛杉矶分校",
        False,
        cite(
            "UCLA Undergraduate Admission",
            "https://admission.ucla.edu/apply",
            "UCLA first-year and transfer applicants apply through the University of California application.",
        ),
    ),
    _uc(
        "ucsd",
        "UC San Diego",
        "加州大学圣地亚哥分校",
        False,
        cite(
            "UC San Diego Admissions",
            "https://admissions.ucsd.edu/",
            "UC San Diego first-year and transfer applicants apply through the University of California application.",
        ),
    ),
    _uc(
        "uc-davis",
        "UC Davis",
        "加州大学戴维斯分校",
        True,
        cite(
            "UC Davis Undergraduate Admissions",
            "https://www.ucdavis.edu/admissions",
            "UC Davis participates in the Transfer Admission Guarantee for eligible California community college students.",
        ),
    ),
    _uc(
        "uc-irvine",
        "UC Irvine",
        "加州大学欧文分校",
        True,
        cite(
            "UC Irvine Transfer Admission Guarantee",
            "https://www.admissions.uci.edu/apply/transfer-students/guaranteed-admissions.php",
            "UC Irvine participates in TAG. Confirm major exclusions on the campus TAG page.",
        ),
    ),
    _uc(
        "ucsb",
        "UC Santa Barbara",
        "加州大学圣塔芭芭拉分校",
        True,
        cite(
            "UC Santa Barbara Transfer Admission Guarantee",
            "https://admissions.sa.ucsb.edu/applying/transfer/tag",
            "UCSB participates in TAG. Confirm major exclusions on the campus TAG page.",
        ),
    ),
    _uc(
        "ucsc",
        "UC Santa Cruz",
        "加州大学圣克鲁兹分校",
        True,
        cite(
            "UC Santa Cruz Transfer Admission Guarantee",
            "https://admissions.ucsc.edu/transfer-admission-guarantee-tag",
            "UC Santa Cruz participates in TAG. Confirm major exclusions on the campus TAG page.",
        ),
    ),
    _uc(
        "uc-riverside",
        "UC Riverside",
        "加州大学河滨分校",
        True,
        cite(
            "UC Riverside Transfer Admission Guarantee",
            "https://admissions.ucr.edu/transfer/transfer-admission-guarantee",
            "UC Riverside participates in TAG for eligible California community college students.",
        ),
    ),
    _uc(
        "uc-merced",
        "UC Merced",
        "加州大学默塞德分校",
        True,
        cite(
            "UC Merced Transfer Admission Guarantee",
            "https://admissions.ucmerced.edu/transfer/tag",
            "UC Merced participates in TAG for eligible California community college students.",
        ),
    ),
    _private(
        "stanford",
        "Stanford University",
        "斯坦福大学",
        cite(
            "Stanford Undergraduate Admission",
            "https://admission.stanford.edu/apply/",
            "Stanford first-year applicants may apply Restrictive Early Action or Regular Decision.",
        ),
        "REA",
        1,
        5,
    ),
    _private(
        "mit",
        "Massachusetts Institute of Technology",
        "麻省理工学院",
        cite(
            "MIT Admissions",
            "https://mitadmissions.org/apply/",
            "MIT first-year applicants may apply Early Action or Regular Action.",
        ),
        "EA",
        1,
        4,
    ),
    _private(
        "cmu",
        "Carnegie Mellon University",
        "卡内基梅隆大学",
        cite(
            "Carnegie Mellon Undergraduate Admission",
            "https://www.cmu.edu/admission/admission",
            "Carnegie Mellon offers Early Decision and Regular Decision plans for first-year applicants.",
        ),
        "ED",
        1,
        3,
    ),
    _private(
        "nyu",
        "New York University",
        "纽约大学",
        cite(
            "NYU Undergraduate Admissions",
            "https://www.nyu.edu/admissions/undergraduate-admissions.html",
            "NYU offers Early Decision I, Early Decision II, and Regular Decision.",
        ),
        "ED",
        1,
        5,
    ),
    _private(
        "umich",
        "University of Michigan",
        "密歇根大学安娜堡分校",
        cite(
            "University of Michigan Office of Undergraduate Admissions",
            "https://admissions.umich.edu/apply",
            "Michigan first-year applicants may apply Early Action or Regular Decision.",
        ),
        "EA",
        2,
        1,
    ),
    _csu(
        "sjsu",
        "San José State University",
        "圣何塞州立大学",
        cite(
            "San José State University Admissions",
            "https://www.sjsu.edu/admissions/",
            "SJSU is a California State University campus. Transfer applicants use Cal State Apply.",
        ),
    ),
    _csu(
        "cal-poly-slo",
        "Cal Poly San Luis Obispo",
        "加州理工州立大学圣路易斯奥比斯波",
        cite(
            "Cal Poly Admissions",
            "https://www.calpoly.edu/admissions",
            "Cal Poly SLO is a California State University campus. Transfer applicants use Cal State Apply.",
        ),
    ),
]

COMMUNITY_COLLEGES: list[CollegeRecord] = [
    {
        "id": "de-anza",
        "name": L("De Anza College", "德安扎学院"),
        "citation": cite("De Anza College", "https://www.deanza.edu/", "De Anza College publishes UC and CSU transfer planning resources."),
    },
    {
        "id": "foothill",
        "name": L("Foothill College", "佛希尔学院"),
        "citation": cite("Foothill College", "https://foothill.edu/", "Foothill College publishes UC transfer course agreements on ASSIST."),
    },
    {
        "id": "smc",
        "name": L("Santa Monica College", "圣莫尼卡学院"),
        "citation": cite("Santa Monica College", "https://www.smc.edu/", "Santa Monica College publishes transfer center guidance for UC and CSU applicants."),
    },
    {
        "id": "dvc",
        "name": L("Diablo Valley College", "迪亚波罗谷学院"),
        "citation": cite("Diablo Valley College", "https://www.dvc.edu/", "Diablo Valley College publishes transfer counseling resources for UC and CSU pathways."),
    },
    {
        "id": "pcc",
        "name": L("Pasadena City College", "帕萨迪纳城市学院"),
        "citation": cite("Pasadena City College", "https://pasadena.edu/", "Pasadena City College documents transfer agreements on ASSIST."),
    },
    {
        "id": "ivc",
        "name": L("Irvine Valley College", "欧文谷学院"),
        "citation": cite("Irvine Valley College", "https://www.ivc.edu/", "Irvine Valley College publishes UC transfer educational plans."),
    },
]


def school_by_id(school_id: str) -> SchoolRecord | None:
    return next((item for item in SCHOOLS if item["id"] == school_id), None)


def college_by_id(college_id: str) -> CollegeRecord | None:
    return next((item for item in COMMUNITY_COLLEGES if item["id"] == college_id), None)


def major_by_slug(slug: str) -> MajorRecord | None:
    return next((item for item in MAJORS if item["slug"] == slug), None)


def schools_for_pathway(pathway: Pathway) -> list[SchoolRecord]:
    return [item for item in SCHOOLS if pathway in item["pathways"]]
