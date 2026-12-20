"""Canonical seeded CA CC → UC/CSU articulation, Cal-GETC, and TAG catalog.

Course codes and unit counts are taken from current college catalogs and
ASSIST.org major-preparation agreements. TAG GPA floors and major exclusions
follow the official UC TAG matrix. Confirm every requirement on ASSIST and
the campus admissions page before applying.
"""

from __future__ import annotations

from typing import Literal, TypedDict

UnitSystem = Literal["semester", "quarter"]
CampusKind = Literal["uc", "csu"]
RequirementPriority = Literal["required", "strongly_recommended"]
CourseStatus = Literal["not_started", "in_progress", "completed"]
TagStatus = Literal["eligible", "on_track", "at_risk", "not_eligible", "not_offered"]

CYCLE = "Fall 2028"
VERIFIED = "2026-12-15"
ASSIST_URL = "https://assist.org/"
CAL_GETC_URL = (
    "https://admission.universityofcalifornia.edu/admission-requirements/"
    "transfer-requirements/preparing-to-transfer/general-education-igetc/cal-getc/"
)
TAG_URL = (
    "https://admission.universityofcalifornia.edu/admission-requirements/"
    "transfer-requirements/uc-transfer-programs/transfer-admission-guarantee-tag.html"
)
TAG_MATRIX_URL = (
    "https://admission.universityofcalifornia.edu/_assets/files/"
    "transfer-requirements/uc-tag-matrix_2026-2027.pdf"
)
UC_TRANSFER_URL = (
    "https://admission.universityofcalifornia.edu/admission-requirements/transfer-requirements/"
)


class Localized(TypedDict):
    en: str
    zh_Hans: str


class Citation(TypedDict):
    sourceName: str
    sourceUrl: str
    cycleYear: str
    lastVerified: str
    snippet: str


class CollegeRecord(TypedDict):
    id: str
    name: Localized
    city: str
    unit_system: UnitSystem
    citation: Citation


class CampusRecord(TypedDict):
    id: str
    name: Localized
    kind: CampusKind
    tag_participates: bool
    citation: Citation


class MajorRecord(TypedDict):
    slug: str
    name: Localized


class ArticulatedCourse(TypedDict):
    code: str
    title: Localized
    units: float


class MajorPrepRequirement(TypedDict):
    id: str
    title: Localized
    priority: RequirementPriority
    courses: list[ArticulatedCourse]
    target_school_ids: list[str]
    citation: Citation


class CalGetcArea(TypedDict):
    id: str
    code: str
    title: Localized
    semester_units: float
    quarter_units: float
    course_count: int
    counts_toward_eleven: bool
    citation: Citation


class TagCampusRule(TypedDict):
    campus_id: str
    participates: bool
    default_gpa_floor: float | None
    major_gpa_floors: dict[str, float]
    excluded_majors: list[str]
    exclusion_notes: dict[str, Localized]
    citation: Citation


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


ASSIST = cite(
    "ASSIST.org",
    ASSIST_URL,
    "ASSIST is the official repository of articulation agreements between California community colleges and UC or CSU.",
)
CAL_GETC = cite(
    "UC Cal-GETC",
    CAL_GETC_URL,
    "Cal-GETC is the unified 11-course, 34-semester-unit general education pattern for California community college transfer to UC and CSU beginning fall 2025.",
)
TAG = cite(
    "UC Transfer Admission Guarantee",
    TAG_URL,
    "TAG is available at six UC campuses. UC Berkeley, UCLA, and UC San Diego do not participate in TAG.",
)
TAG_MATRIX = cite(
    "UC TAG matrix 2026–27",
    TAG_MATRIX_URL,
    "The UC TAG matrix lists campus GPA floors, excluded majors, and shared unit and English/math rules.",
)
UC_TRANSFER = cite(
    "University of California Transfer Admissions",
    UC_TRANSFER_URL,
    "California community college students apply to the University of California during the fall filing period and need 60 semester units of UC-transferable credit.",
)

DEFAULT_CC_ID = "de-anza"
DEFAULT_MAJOR_SLUG = "computer-science"
DEFAULT_TARGET_SCHOOL_IDS = [
    "uc-berkeley",
    "ucla",
    "ucsd",
    "uc-davis",
    "uc-irvine",
    "ucsb",
    "ucsc",
    "uc-riverside",
]

COMMUNITY_COLLEGES: list[CollegeRecord] = [
    {
        "id": "de-anza",
        "name": L("De Anza College", "德安扎学院"),
        "city": "Cupertino",
        "unit_system": "quarter",
        "citation": cite(
            "De Anza College",
            "https://www.deanza.edu/",
            "De Anza College uses the quarter unit system. UC transfer requires 90 quarter units of UC-transferable credit.",
        ),
    },
    {
        "id": "foothill",
        "name": L("Foothill College", "佛希尔学院"),
        "city": "Los Altos Hills",
        "unit_system": "quarter",
        "citation": cite(
            "Foothill College",
            "https://foothill.edu/",
            "Foothill College uses the quarter unit system and publishes UC transfer course agreements on ASSIST.",
        ),
    },
    {
        "id": "smc",
        "name": L("Santa Monica College", "圣莫尼卡学院"),
        "city": "Santa Monica",
        "unit_system": "semester",
        "citation": cite(
            "Santa Monica College",
            "https://www.smc.edu/",
            "Santa Monica College uses the semester unit system. UC transfer requires 60 semester units of UC-transferable credit.",
        ),
    },
    {
        "id": "dvc",
        "name": L("Diablo Valley College", "迪亚波罗谷学院"),
        "city": "Pleasant Hill",
        "unit_system": "semester",
        "citation": cite(
            "Diablo Valley College",
            "https://www.dvc.edu/",
            "Diablo Valley College uses the semester unit system and publishes UC and CSU articulation on ASSIST.",
        ),
    },
    {
        "id": "pcc",
        "name": L("Pasadena City College", "帕萨迪纳城市学院"),
        "city": "Pasadena",
        "unit_system": "semester",
        "citation": cite(
            "Pasadena City College",
            "https://pasadena.edu/",
            "Pasadena City College uses the semester unit system and documents transfer agreements on ASSIST.",
        ),
    },
    {
        "id": "ivc",
        "name": L("Irvine Valley College", "欧文谷学院"),
        "city": "Irvine",
        "unit_system": "semester",
        "citation": cite(
            "Irvine Valley College",
            "https://www.ivc.edu/",
            "Irvine Valley College uses the semester unit system and publishes UC transfer educational plans for computer science.",
        ),
    },
]

CAMPUSES: list[CampusRecord] = [
    {
        "id": "uc-berkeley",
        "name": L("UC Berkeley", "加州大学伯克利分校"),
        "kind": "uc",
        "tag_participates": False,
        "citation": cite(
            "UC Berkeley Office of Undergraduate Admissions",
            "https://admissions.berkeley.edu/apply-to-berkeley/",
            "UC Berkeley does not participate in TAG. Transfer applicants apply in the regular UC filing period.",
        ),
    },
    {
        "id": "ucla",
        "name": L("UCLA", "加州大学洛杉矶分校"),
        "kind": "uc",
        "tag_participates": False,
        "citation": cite(
            "UCLA Undergraduate Admission",
            "https://admission.ucla.edu/apply",
            "UCLA does not participate in TAG. Transfer applicants apply in the regular UC filing period.",
        ),
    },
    {
        "id": "ucsd",
        "name": L("UC San Diego", "加州大学圣地亚哥分校"),
        "kind": "uc",
        "tag_participates": False,
        "citation": cite(
            "UC San Diego Admissions",
            "https://admissions.ucsd.edu/",
            "UC San Diego does not participate in TAG. Transfer applicants apply in the regular UC filing period.",
        ),
    },
    {
        "id": "uc-davis",
        "name": L("UC Davis", "加州大学戴维斯分校"),
        "kind": "uc",
        "tag_participates": True,
        "citation": cite(
            "UC Davis Transfer Admission Guarantee",
            "https://www.ucdavis.edu/admissions/undergraduate/transfer/transfer-admission-guarantee/requirements",
            "UC Davis participates in TAG. Computer Science and Data Science are not available through TAG.",
        ),
    },
    {
        "id": "uc-irvine",
        "name": L("UC Irvine", "加州大学欧文分校"),
        "kind": "uc",
        "tag_participates": True,
        "citation": cite(
            "UC Irvine Transfer Admission Guarantee",
            "https://www.admissions.uci.edu/apply/transfer-students/guaranteed-admissions.php",
            "UC Irvine participates in TAG with a 3.4 GPA floor. Donald Bren ICS majors, including Computer Science, do not offer TAG.",
        ),
    },
    {
        "id": "ucsb",
        "name": L("UC Santa Barbara", "加州大学圣塔芭芭拉分校"),
        "kind": "uc",
        "tag_participates": True,
        "citation": cite(
            "UC Santa Barbara Transfer Admission Guarantee",
            "https://admissions.sa.ucsb.edu/applying/transfer/tag",
            "UCSB participates in TAG with a 3.4 GPA floor. College of Engineering majors, including Computer Science, do not offer TAG.",
        ),
    },
    {
        "id": "ucsc",
        "name": L("UC Santa Cruz", "加州大学圣克鲁兹分校"),
        "kind": "uc",
        "tag_participates": True,
        "citation": cite(
            "UC Santa Cruz Transfer Admission Guarantee",
            "https://admissions.ucsc.edu/transfer-admission-guarantee-tag",
            "UC Santa Cruz participates in TAG with a 3.0 GPA floor. Computer Science B.A. and B.S. do not offer TAG.",
        ),
    },
    {
        "id": "uc-riverside",
        "name": L("UC Riverside", "加州大学河滨分校"),
        "kind": "uc",
        "tag_participates": True,
        "citation": cite(
            "UC Riverside Transfer Admission Guarantee",
            "https://admissions.ucr.edu/transfer/transfer-admission-guarantee",
            "UC Riverside participates in TAG. Computer Science requires a 3.6 UC GPA on the published TAG matrix.",
        ),
    },
    {
        "id": "uc-merced",
        "name": L("UC Merced", "加州大学默塞德分校"),
        "kind": "uc",
        "tag_participates": True,
        "citation": cite(
            "UC Merced Transfer Admission Guarantee",
            "https://admissions.ucmerced.edu/transfer/tag",
            "UC Merced participates in TAG. Engineering majors use a 3.0 GPA floor; Social Sciences, Humanities and Arts use 2.8.",
        ),
    },
    {
        "id": "sjsu",
        "name": L("San José State University", "圣何塞州立大学"),
        "kind": "csu",
        "tag_participates": False,
        "citation": cite(
            "San José State University Admissions",
            "https://www.sjsu.edu/admissions/",
            "SJSU is a California State University campus. UC TAG does not apply to CSU admission.",
        ),
    },
    {
        "id": "cal-poly-slo",
        "name": L("Cal Poly San Luis Obispo", "加州理工州立大学圣路易斯奥比斯波"),
        "kind": "csu",
        "tag_participates": False,
        "citation": cite(
            "Cal Poly Admissions",
            "https://www.calpoly.edu/admissions",
            "Cal Poly SLO is a California State University campus. UC TAG does not apply to CSU admission.",
        ),
    },
]

MAJORS: list[MajorRecord] = [
    {"slug": "computer-science", "name": L("Computer Science", "计算机科学")},
    {"slug": "data-science", "name": L("Data Science", "数据科学")},
    {"slug": "economics", "name": L("Economics / Business Economics", "经济学 / 商业经济学")},
    {"slug": "electrical-engineering", "name": L("Electrical Engineering", "电气工程")},
    {"slug": "mechanical-engineering", "name": L("Mechanical Engineering", "机械工程")},
]


def course(code: str, en: str, zh: str, units: float) -> ArticulatedCourse:
    return {"code": code, "title": L(en, zh), "units": units}


def requirement(
    req_id: str,
    en: str,
    zh: str,
    priority: RequirementPriority,
    courses: list[ArticulatedCourse],
    target_school_ids: list[str] | None = None,
) -> MajorPrepRequirement:
    return {
        "id": req_id,
        "title": L(en, zh),
        "priority": priority,
        "courses": courses,
        "target_school_ids": target_school_ids or [],
        "citation": ASSIST,
    }


ALL_TARGETS = [campus["id"] for campus in CAMPUSES]
UC_TARGETS = [campus["id"] for campus in CAMPUSES if campus["kind"] == "uc"]


def _cs_deanza() -> list[MajorPrepRequirement]:
    return [
        requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("CIS 22A", "Beginning Programming Methodologies in C++", "C++ 程序设计入门", 4.5)]),
        requirement("cs-prog-2", "Programming II", "程序设计 II", "required", [course("CIS 22B", "Intermediate Programming Methodologies in C++", "C++ 中级程序设计", 4.5)]),
        requirement("cs-ds", "Data structures", "数据结构", "required", [course("CIS 22C", "Data Abstraction and Structures", "数据结构", 4.5)]),
        requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 1A", "Calculus I", "微积分 I", 5.0)]),
        requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 1B", "Calculus II", "微积分 II", 5.0)]),
        requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 1C", "Calculus III", "微积分 III", 5.0)]),
        requirement("calc-4", "Further calculus", "后续微积分", "strongly_recommended", [course("MATH 1D", "Calculus IV", "微积分 IV", 5.0)]),
        requirement("de", "Differential equations", "微分方程", "strongly_recommended", [course("MATH 2A", "Differential Equations", "微分方程", 5.0)]),
        requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 2B", "Linear Algebra", "线性代数", 5.0)]),
        requirement("discrete", "Discrete mathematics", "离散数学", "required", [course("MATH 22", "Discrete Mathematics", "离散数学", 5.0)]),
        requirement("phys-1", "Physics I with lab", "物理 I（含实验）", "required", [course("PHYS 4A", "Physics for Scientists and Engineers I", "理工物理 I", 6.0)]),
        requirement("phys-2", "Physics II with lab", "物理 II（含实验）", "strongly_recommended", [course("PHYS 4B", "Physics for Scientists and Engineers II", "理工物理 II", 6.0)]),
        requirement("phys-3", "Physics III with lab", "物理 III（含实验）", "strongly_recommended", [course("PHYS 4C", "Physics for Scientists and Engineers III", "理工物理 III", 6.0)]),
    ]


def _cs_foothill() -> list[MajorPrepRequirement]:
    return [
        requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("C S 2A", "Object-Oriented Programming Methodologies in C++", "C++ 面向对象程序设计", 4.5)]),
        requirement("cs-prog-2", "Programming II", "程序设计 II", "required", [course("C S 2B", "Intermediate Software Design in C++", "C++ 中级软件设计", 4.5)]),
        requirement("cs-ds", "Data structures", "数据结构", "required", [course("C S 2C", "Advanced Data Structures and Algorithms in C++", "C++ 高级数据结构与算法", 4.5)]),
        requirement("arch", "Computer architecture", "计算机体系结构", "strongly_recommended", [course("C S 10", "Computer Architecture and Organization", "计算机体系结构与组成", 4.5)]),
        requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 1A", "Calculus", "微积分 I", 5.0)]),
        requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 1B", "Calculus", "微积分 II", 5.0)]),
        requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 1C", "Calculus", "微积分 III", 5.0)]),
        requirement("calc-4", "Further calculus", "后续微积分", "strongly_recommended", [course("MATH 1D", "Calculus", "微积分 IV", 5.0)]),
        requirement("de", "Differential equations", "微分方程", "strongly_recommended", [course("MATH 2A", "Differential Equations", "微分方程", 5.0)]),
        requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 2B", "Linear Algebra", "线性代数", 5.0)]),
        requirement("discrete", "Discrete mathematics", "离散数学", "required", [course("MATH 22", "Discrete Mathematics", "离散数学", 5.0)]),
        requirement("phys-1", "Physics I", "物理 I", "required", [course("PHYS 4A", "General Physics (Calculus)", "微积分物理 I", 6.0)]),
        requirement("phys-2", "Physics II", "物理 II", "strongly_recommended", [course("PHYS 4B", "General Physics (Calculus)", "微积分物理 II", 6.0)]),
        requirement("phys-3", "Physics III", "物理 III", "strongly_recommended", [course("PHYS 4C", "General Physics (Calculus)", "微积分物理 III", 6.0)]),
    ]


def _cs_smc() -> list[MajorPrepRequirement]:
    return [
        requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("CS 52", "C++ Programming", "C++ 程序设计", 3.0)]),
        requirement("cs-ds", "Data structures", "数据结构", "required", [course("CS 20A", "Data Structures with C++", "C++ 数据结构", 3.0), course("CS 20B", "Data Structures with Java", "Java 数据结构", 3.0)]),
        requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 7", "Calculus 1", "微积分 1", 5.0)]),
        requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 8", "Calculus 2", "微积分 2", 5.0)]),
        requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 11", "Multivariable Calculus", "多元微积分", 5.0)]),
        requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 13", "Linear Algebra", "线性代数", 3.0)]),
        requirement("de", "Differential equations", "微分方程", "strongly_recommended", [course("MATH 15", "Ordinary Differential Equations", "常微分方程", 3.0)]),
        requirement("discrete", "Discrete mathematics", "离散数学", "required", [course("MATH 10", "Discrete Structures", "离散结构", 3.0)]),
        requirement("phys-1", "Physics I with lab", "物理 I（含实验）", "required", [course("PHYS 21", "General Physics I", "普通物理 I", 5.0)]),
        requirement("phys-2", "Physics II with lab", "物理 II（含实验）", "strongly_recommended", [course("PHYS 22", "General Physics II", "普通物理 II", 5.0)]),
        requirement("phys-3", "Physics III with lab", "物理 III（含实验）", "strongly_recommended", [course("PHYS 23", "General Physics III", "普通物理 III", 5.0)]),
    ]


def _cs_dvc() -> list[MajorPrepRequirement]:
    return [
        requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("COMSC 165", "Advanced Programming with C and C++", "C 与 C++ 高级程序设计", 4.0)]),
        requirement("cs-prog-2", "Programming II", "程序设计 II", "required", [course("COMSC 200", "Object Oriented Programming C++", "C++ 面向对象程序设计", 4.0)]),
        requirement("cs-ds", "Data structures", "数据结构", "required", [course("COMSC 210", "Program Design and Data Structures", "程序设计与数据结构", 4.0)]),
        requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 192", "Analytic Geometry and Calculus I", "解析几何与微积分 I", 5.0)]),
        requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 193", "Analytic Geometry and Calculus II", "解析几何与微积分 II", 5.0)]),
        requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 292", "Analytic Geometry and Calculus III", "解析几何与微积分 III", 5.0)]),
        requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 194", "Linear Algebra", "线性代数", 3.0)]),
        requirement("de", "Differential equations", "微分方程", "strongly_recommended", [course("MATH 294", "Differential Equations", "微分方程", 5.0)]),
        requirement("discrete", "Discrete mathematics", "离散数学", "required", [course("MATH 195", "Discrete Mathematics", "离散数学", 4.0)]),
        requirement("phys-1", "Physics I", "物理 I", "required", [course("PHYS 130", "Physics for Engineers and Scientists A", "理工物理 A", 4.0)]),
        requirement("phys-2", "Physics II", "物理 II", "strongly_recommended", [course("PHYS 230", "Physics for Engineers and Scientists B", "理工物理 B", 4.0)]),
        requirement("phys-3", "Physics III", "物理 III", "strongly_recommended", [course("PHYS 231", "Physics for Engineers and Scientists C", "理工物理 C", 4.0)]),
    ]


def _cs_pcc() -> list[MajorPrepRequirement]:
    return [
        requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("CS 002", "Fundamentals of Computer Science I", "计算机科学基础 I", 4.0)]),
        requirement("cs-prog-2", "Programming II", "程序设计 II", "required", [course("CS 003A", "Fundamentals of Computer Science II (C++)", "计算机科学基础 II（C++）", 3.0)]),
        requirement("cs-ds", "Data structures", "数据结构", "required", [course("CS 008", "Fundamentals of Computer Science III with Data Structures", "数据结构", 3.0)]),
        requirement("discrete", "Discrete mathematics", "离散数学", "required", [course("CS 045", "Discrete Structures with Computer Science Applications", "离散结构", 4.0)]),
        requirement("arch", "Computer architecture", "计算机体系结构", "strongly_recommended", [course("CS 066", "Computer Architecture and Assembly Language Programming", "计算机体系结构与汇编", 3.0)]),
        requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 005A", "Calculus I: Late Transcendentals", "微积分 I", 5.0)]),
        requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 005B", "Calculus II: Late Transcendentals", "微积分 II", 5.0)]),
        requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 005C", "Calculus III: Late Transcendentals", "微积分 III", 5.0)]),
        requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 008", "Linear Algebra", "线性代数", 3.0)]),
        requirement("de", "Differential equations", "微分方程", "strongly_recommended", [course("MATH 007", "Differential Equations", "微分方程", 4.0)]),
        requirement("phys-1", "Physics I", "物理 I", "required", [course("PHYS 008A", "Physics for Scientists and Engineers I: Mechanics", "理工物理 I：力学", 5.0)]),
        requirement("phys-2", "Physics II", "物理 II", "strongly_recommended", [course("PHYS 008B", "Physics for Scientists and Engineers II", "理工物理 II", 5.0)]),
        requirement("phys-3", "Physics III", "物理 III", "strongly_recommended", [course("PHYS 008C", "Physics for Scientists and Engineers III", "理工物理 III", 5.0)]),
    ]


def _cs_ivc() -> list[MajorPrepRequirement]:
    return [
        requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("CS 36", "C Programming", "C 程序设计", 3.0)]),
        requirement("cs-prog-2", "Programming II", "程序设计 II", "required", [course("CS 37", "C++ Programming", "C++ 程序设计", 3.0)]),
        requirement("cs-ds", "Data structures", "数据结构", "required", [course("CS 41", "Data Structures", "数据结构", 3.0)]),
        requirement("discrete", "Discrete mathematics", "离散数学", "required", [course("CS 6A", "Computer Discrete Mathematics I", "离散数学 I", 3.0)]),
        requirement("arch", "Computer organization", "计算机组成", "strongly_recommended", [course("CS 40A", "Computer Organization and Assembly Language I", "计算机组成与汇编 I", 3.0)]),
        requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 3A", "Analytic Geometry and Calculus I", "解析几何与微积分 I", 5.0)]),
        requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 3B", "Analytic Geometry and Calculus II", "解析几何与微积分 II", 5.0)]),
        requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 4A", "Analytic Geometry and Calculus III", "解析几何与微积分 III", 5.0)]),
        requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 26", "Introduction to Linear Algebra", "线性代数导论", 4.0)]),
        requirement("de", "Differential equations", "微分方程", "strongly_recommended", [course("MATH 24", "Elementary Differential Equations", "微分方程", 4.0)]),
        requirement("phys-1", "Physics I", "物理 I", "required", [course("PHYS 4A", "General Physics", "普通物理 I", 4.0)]),
        requirement("phys-2", "Physics II", "物理 II", "strongly_recommended", [course("PHYS 4B", "General Physics", "普通物理 II", 4.0)]),
        requirement("phys-3", "Physics III", "物理 III", "strongly_recommended", [course("PHYS 4C", "General Physics", "普通物理 III", 4.0)]),
    ]


ARTICULATION: dict[tuple[str, str], list[MajorPrepRequirement]] = {}


def _register(cc_id: str, major: str, reqs: list[MajorPrepRequirement]) -> None:
    ARTICULATION[(cc_id, major)] = reqs


_register("de-anza", "computer-science", _cs_deanza())
_register("foothill", "computer-science", _cs_foothill())
_register("smc", "computer-science", _cs_smc())
_register("dvc", "computer-science", _cs_dvc())
_register("pcc", "computer-science", _cs_pcc())
_register("ivc", "computer-science", _cs_ivc())

ARTICULATION[("de-anza", "data-science")] = [
    requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 1A", "Calculus I", "微积分 I", 5.0)]),
    requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 1B", "Calculus II", "微积分 II", 5.0)]),
    requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 1C", "Calculus III", "微积分 III", 5.0)]),
    requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 2B", "Linear Algebra", "线性代数", 5.0)]),
    requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("CIS 22A", "Beginning Programming Methodologies in C++", "C++ 程序设计入门", 4.5)]),
    requirement("stats", "Statistics", "统计学", "required", [course("STAT C1000", "Introduction to Statistics", "统计学导论", 5.0)]),
    requirement("discrete", "Discrete mathematics", "离散数学", "strongly_recommended", [course("MATH 22", "Discrete Mathematics", "离散数学", 5.0)]),
]
ARTICULATION[("foothill", "data-science")] = [
    requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 1A", "Calculus", "微积分 I", 5.0)]),
    requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 1B", "Calculus", "微积分 II", 5.0)]),
    requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 1C", "Calculus", "微积分 III", 5.0)]),
    requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 2B", "Linear Algebra", "线性代数", 5.0)]),
    requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("C S 3A", "Object-Oriented Programming Methodologies in Python", "Python 面向对象程序设计", 4.5)]),
    requirement("stats", "Statistics", "统计学", "required", [course("MATH 10", "Elementary Statistics", "初等统计", 5.0)]),
    requirement("ds-intro", "Introduction to data science", "数据科学导论", "strongly_recommended", [course("C S 8A", "Introduction to Data Science", "数据科学导论", 4.5)]),
]
ARTICULATION[("smc", "data-science")] = [
    requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 7", "Calculus 1", "微积分 1", 5.0)]),
    requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 8", "Calculus 2", "微积分 2", 5.0)]),
    requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 11", "Multivariable Calculus", "多元微积分", 5.0)]),
    requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 13", "Linear Algebra", "线性代数", 3.0)]),
    requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("CS 52", "C++ Programming", "C++ 程序设计", 3.0)]),
    requirement("stats", "Statistics", "统计学", "required", [course("STAT C1000", "Introduction to Statistics", "统计学导论", 4.0)]),
]
ARTICULATION[("dvc", "data-science")] = [
    requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 192", "Analytic Geometry and Calculus I", "解析几何与微积分 I", 5.0)]),
    requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 193", "Analytic Geometry and Calculus II", "解析几何与微积分 II", 5.0)]),
    requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 292", "Analytic Geometry and Calculus III", "解析几何与微积分 III", 5.0)]),
    requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 194", "Linear Algebra", "线性代数", 3.0)]),
    requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("COMSC 110", "Introduction to Programming", "程序设计导论", 4.0)]),
    requirement("stats", "Statistics", "统计学", "required", [course("STAT C1000", "Introduction to Statistics", "统计学导论", 4.0)]),
]
ARTICULATION[("pcc", "data-science")] = [
    requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 005A", "Calculus I: Late Transcendentals", "微积分 I", 5.0)]),
    requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 005B", "Calculus II: Late Transcendentals", "微积分 II", 5.0)]),
    requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 005C", "Calculus III: Late Transcendentals", "微积分 III", 5.0)]),
    requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 008", "Linear Algebra", "线性代数", 3.0)]),
    requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("CS 003C", "Fundamentals of Computer Science (Python)", "Python 程序设计", 3.0)]),
    requirement("stats", "Statistics", "统计学", "required", [course("STAT C1000", "Introduction to Statistics", "统计学导论", 4.0)]),
]
ARTICULATION[("ivc", "data-science")] = [
    requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 3A", "Analytic Geometry and Calculus I", "解析几何与微积分 I", 5.0)]),
    requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 3B", "Analytic Geometry and Calculus II", "解析几何与微积分 II", 5.0)]),
    requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 4A", "Analytic Geometry and Calculus III", "解析几何与微积分 III", 5.0)]),
    requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 26", "Introduction to Linear Algebra", "线性代数导论", 4.0)]),
    requirement("cs-prog-1", "Programming I", "程序设计 I", "required", [course("CS 37", "C++ Programming", "C++ 程序设计", 3.0)]),
    requirement("stats", "Statistics", "统计学", "required", [course("STAT C1000", "Introduction to Statistics", "统计学导论", 4.0)]),
]

ARTICULATION[("de-anza", "economics")] = [
    requirement("econ-micro", "Microeconomics", "微观经济学", "required", [course("ECON 2", "Principles of Microeconomics", "微观经济学原理", 5.0)]),
    requirement("econ-macro", "Macroeconomics", "宏观经济学", "required", [course("ECON 1", "Principles of Macroeconomics", "宏观经济学原理", 5.0)]),
    requirement("calc-1", "Calculus", "微积分", "required", [course("MATH 1A", "Calculus I", "微积分 I", 5.0)]),
    requirement("calc-2", "Further calculus", "后续微积分", "strongly_recommended", [course("MATH 1B", "Calculus II", "微积分 II", 5.0)]),
    requirement("stats", "Statistics", "统计学", "required", [course("STAT C1000", "Introduction to Statistics", "统计学导论", 5.0)]),
    requirement("acct", "Financial accounting", "财务会计", "strongly_recommended", [course("ACCT 1A", "Financial Accounting I", "财务会计 I", 5.0)]),
]
ARTICULATION[("foothill", "economics")] = [
    requirement("econ-micro", "Microeconomics", "微观经济学", "required", [course("ECON 1B", "Principles of Microeconomics", "微观经济学原理", 5.0)]),
    requirement("econ-macro", "Macroeconomics", "宏观经济学", "required", [course("ECON 1A", "Principles of Macroeconomics", "宏观经济学原理", 5.0)]),
    requirement("calc-1", "Calculus", "微积分", "required", [course("MATH 1A", "Calculus", "微积分 I", 5.0)]),
    requirement("calc-2", "Further calculus", "后续微积分", "strongly_recommended", [course("MATH 1B", "Calculus", "微积分 II", 5.0)]),
    requirement("stats", "Statistics", "统计学", "required", [course("MATH 10", "Elementary Statistics", "初等统计", 5.0)]),
    requirement("acct", "Financial accounting", "财务会计", "strongly_recommended", [course("ACTG 1A", "Financial Accounting", "财务会计", 5.0)]),
]
ARTICULATION[("smc", "economics")] = [
    requirement("econ-micro", "Microeconomics", "微观经济学", "required", [course("ECON 1", "Principles of Microeconomics", "微观经济学原理", 3.0)]),
    requirement("econ-macro", "Macroeconomics", "宏观经济学", "required", [course("ECON 2", "Principles of Macroeconomics", "宏观经济学原理", 3.0)]),
    requirement("calc-1", "Calculus", "微积分", "required", [course("MATH 7", "Calculus 1", "微积分 1", 5.0)]),
    requirement("calc-2", "Further calculus", "后续微积分", "strongly_recommended", [course("MATH 8", "Calculus 2", "微积分 2", 5.0)]),
    requirement("stats", "Statistics", "统计学", "required", [course("STAT C1000", "Introduction to Statistics", "统计学导论", 4.0)]),
    requirement("acct", "Financial accounting", "财务会计", "strongly_recommended", [course("ACCTG 1", "Introduction to Financial Accounting", "财务会计导论", 5.0)]),
]
ARTICULATION[("dvc", "economics")] = [
    requirement("econ-micro", "Microeconomics", "微观经济学", "required", [course("ECON 220", "Principles of Microeconomics", "微观经济学原理", 3.0)]),
    requirement("econ-macro", "Macroeconomics", "宏观经济学", "required", [course("ECON 221", "Principles of Macroeconomics", "宏观经济学原理", 3.0)]),
    requirement("calc-1", "Calculus", "微积分", "required", [course("MATH 192", "Analytic Geometry and Calculus I", "解析几何与微积分 I", 5.0)]),
    requirement("calc-2", "Further calculus", "后续微积分", "strongly_recommended", [course("MATH 193", "Analytic Geometry and Calculus II", "解析几何与微积分 II", 5.0)]),
    requirement("stats", "Statistics", "统计学", "required", [course("STAT C1000", "Introduction to Statistics", "统计学导论", 4.0)]),
    requirement("acct", "Financial accounting", "财务会计", "strongly_recommended", [course("ACCT 120", "Financial Accounting", "财务会计", 4.0)]),
]
ARTICULATION[("pcc", "economics")] = [
    requirement("econ-micro", "Microeconomics", "微观经济学", "required", [course("ECON 001A", "Principles of Microeconomics", "微观经济学原理", 3.0)]),
    requirement("econ-macro", "Macroeconomics", "宏观经济学", "required", [course("ECON 001B", "Principles of Macroeconomics", "宏观经济学原理", 3.0)]),
    requirement("calc-1", "Calculus", "微积分", "required", [course("MATH 005A", "Calculus I: Late Transcendentals", "微积分 I", 5.0)]),
    requirement("stats", "Statistics", "统计学", "required", [course("STAT C1000", "Introduction to Statistics", "统计学导论", 4.0)]),
    requirement("acct", "Financial accounting", "财务会计", "strongly_recommended", [course("ACCT 001A", "Financial Accounting", "财务会计", 4.0)]),
]
ARTICULATION[("ivc", "economics")] = [
    requirement("econ-micro", "Microeconomics", "微观经济学", "required", [course("ECON 2", "Principles of Microeconomics", "微观经济学原理", 3.0)]),
    requirement("econ-macro", "Macroeconomics", "宏观经济学", "required", [course("ECON 1", "Principles of Macroeconomics", "宏观经济学原理", 3.0)]),
    requirement("calc-1", "Calculus", "微积分", "required", [course("MATH 3A", "Analytic Geometry and Calculus I", "解析几何与微积分 I", 5.0)]),
    requirement("stats", "Statistics", "统计学", "required", [course("STAT C1000", "Introduction to Statistics", "统计学导论", 4.0)]),
    requirement("acct", "Financial accounting", "财务会计", "strongly_recommended", [course("ACCT 1A", "Financial Accounting", "财务会计", 4.0)]),
]


def _eng_math_physics_deanza() -> tuple[list[MajorPrepRequirement], list[MajorPrepRequirement]]:
    math = [
        requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 1A", "Calculus I", "微积分 I", 5.0)]),
        requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 1B", "Calculus II", "微积分 II", 5.0)]),
        requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 1C", "Calculus III", "微积分 III", 5.0)]),
        requirement("calc-4", "Further calculus", "后续微积分", "required", [course("MATH 1D", "Calculus IV", "微积分 IV", 5.0)]),
        requirement("de", "Differential equations", "微分方程", "required", [course("MATH 2A", "Differential Equations", "微分方程", 5.0)]),
        requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 2B", "Linear Algebra", "线性代数", 5.0)]),
    ]
    physics = [
        requirement("phys-1", "Physics I with lab", "物理 I（含实验）", "required", [course("PHYS 4A", "Physics for Scientists and Engineers I", "理工物理 I", 6.0)]),
        requirement("phys-2", "Physics II with lab", "物理 II（含实验）", "required", [course("PHYS 4B", "Physics for Scientists and Engineers II", "理工物理 II", 6.0)]),
        requirement("phys-3", "Physics III with lab", "物理 III（含实验）", "required", [course("PHYS 4C", "Physics for Scientists and Engineers III", "理工物理 III", 6.0)]),
    ]
    return math, physics


_math, _phys = _eng_math_physics_deanza()
ARTICULATION[("de-anza", "electrical-engineering")] = _math + _phys + [
    requirement("chem-1", "General chemistry", "普通化学", "required", [course("CHEM 1A", "General Chemistry I", "普通化学 I", 6.0)]),
    requirement("prog", "Programming for engineers", "工程程序设计", "strongly_recommended", [course("CIS 22A", "Beginning Programming Methodologies in C++", "C++ 程序设计入门", 4.5)]),
    requirement("circuits", "Electric circuits", "电路", "strongly_recommended", [course("ENGR 37", "Circuit Analysis", "电路分析", 4.5)]),
]
ARTICULATION[("de-anza", "mechanical-engineering")] = _math + _phys + [
    requirement("chem-1", "General chemistry", "普通化学", "required", [course("CHEM 1A", "General Chemistry I", "普通化学 I", 6.0)]),
    requirement("statics", "Statics", "静力学", "strongly_recommended", [course("ENGR 36", "Engineering Mechanics: Statics", "工程力学：静力学", 4.5)]),
]

ARTICULATION[("foothill", "electrical-engineering")] = [
    requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 1A", "Calculus", "微积分 I", 5.0)]),
    requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 1B", "Calculus", "微积分 II", 5.0)]),
    requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 1C", "Calculus", "微积分 III", 5.0)]),
    requirement("calc-4", "Further calculus", "后续微积分", "required", [course("MATH 1D", "Calculus", "微积分 IV", 5.0)]),
    requirement("de", "Differential equations", "微分方程", "required", [course("MATH 2A", "Differential Equations", "微分方程", 5.0)]),
    requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 2B", "Linear Algebra", "线性代数", 5.0)]),
    requirement("phys-1", "Physics I", "物理 I", "required", [course("PHYS 4A", "General Physics (Calculus)", "微积分物理 I", 6.0)]),
    requirement("phys-2", "Physics II", "物理 II", "required", [course("PHYS 4B", "General Physics (Calculus)", "微积分物理 II", 6.0)]),
    requirement("phys-3", "Physics III", "物理 III", "required", [course("PHYS 4C", "General Physics (Calculus)", "微积分物理 III", 6.0)]),
    requirement("chem-1", "General chemistry", "普通化学", "required", [course("CHEM 1A", "General Chemistry", "普通化学 I", 6.0)]),
    requirement("prog", "Programming for engineers", "工程程序设计", "strongly_recommended", [course("C S 2A", "Object-Oriented Programming Methodologies in C++", "C++ 面向对象程序设计", 4.5)]),
]
ARTICULATION[("foothill", "mechanical-engineering")] = [
    item for item in ARTICULATION[("foothill", "electrical-engineering")] if item["id"] != "prog"
] + [
    requirement("statics", "Statics", "静力学", "strongly_recommended", [course("ENGR 35", "Statics", "静力学", 4.5)]),
]

ARTICULATION[("smc", "electrical-engineering")] = [
    requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 7", "Calculus 1", "微积分 1", 5.0)]),
    requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 8", "Calculus 2", "微积分 2", 5.0)]),
    requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 11", "Multivariable Calculus", "多元微积分", 5.0)]),
    requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 13", "Linear Algebra", "线性代数", 3.0)]),
    requirement("de", "Differential equations", "微分方程", "required", [course("MATH 15", "Ordinary Differential Equations", "常微分方程", 3.0)]),
    requirement("phys-1", "Physics I", "物理 I", "required", [course("PHYS 21", "General Physics I", "普通物理 I", 5.0)]),
    requirement("phys-2", "Physics II", "物理 II", "required", [course("PHYS 22", "General Physics II", "普通物理 II", 5.0)]),
    requirement("phys-3", "Physics III", "物理 III", "required", [course("PHYS 23", "General Physics III", "普通物理 III", 5.0)]),
    requirement("chem-1", "General chemistry", "普通化学", "required", [course("CHEM 11", "General Chemistry I", "普通化学 I", 5.0)]),
    requirement("prog", "Programming for engineers", "工程程序设计", "strongly_recommended", [course("CS 52", "C++ Programming", "C++ 程序设计", 3.0)]),
]
ARTICULATION[("smc", "mechanical-engineering")] = [
    item for item in ARTICULATION[("smc", "electrical-engineering")] if item["id"] != "prog"
]

ARTICULATION[("dvc", "electrical-engineering")] = [
    requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 192", "Analytic Geometry and Calculus I", "解析几何与微积分 I", 5.0)]),
    requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 193", "Analytic Geometry and Calculus II", "解析几何与微积分 II", 5.0)]),
    requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 292", "Analytic Geometry and Calculus III", "解析几何与微积分 III", 5.0)]),
    requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 194", "Linear Algebra", "线性代数", 3.0)]),
    requirement("de", "Differential equations", "微分方程", "required", [course("MATH 294", "Differential Equations", "微分方程", 5.0)]),
    requirement("phys-1", "Physics I", "物理 I", "required", [course("PHYS 130", "Physics for Engineers and Scientists A", "理工物理 A", 4.0)]),
    requirement("phys-2", "Physics II", "物理 II", "required", [course("PHYS 230", "Physics for Engineers and Scientists B", "理工物理 B", 4.0)]),
    requirement("phys-3", "Physics III", "物理 III", "required", [course("PHYS 231", "Physics for Engineers and Scientists C", "理工物理 C", 4.0)]),
    requirement("chem-1", "General chemistry", "普通化学", "required", [course("CHEM 120", "General College Chemistry I", "普通化学 I", 5.0)]),
    requirement("prog", "Programming for engineers", "工程程序设计", "strongly_recommended", [course("COMSC 165", "Advanced Programming with C and C++", "C 与 C++ 高级程序设计", 4.0)]),
    requirement("circuits", "Electric circuits", "电路", "strongly_recommended", [course("ENGIN 135", "Electric Circuit Analysis", "电路分析", 3.0)]),
]
ARTICULATION[("dvc", "mechanical-engineering")] = [
    item for item in ARTICULATION[("dvc", "electrical-engineering")] if item["id"] not in {"prog", "circuits"}
] + [
    requirement("statics", "Statics", "静力学", "strongly_recommended", [course("ENGIN 120", "Engineering Mechanics: Statics", "工程力学：静力学", 3.0)]),
]

ARTICULATION[("pcc", "electrical-engineering")] = [
    requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 005A", "Calculus I: Late Transcendentals", "微积分 I", 5.0)]),
    requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 005B", "Calculus II: Late Transcendentals", "微积分 II", 5.0)]),
    requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 005C", "Calculus III: Late Transcendentals", "微积分 III", 5.0)]),
    requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 008", "Linear Algebra", "线性代数", 3.0)]),
    requirement("de", "Differential equations", "微分方程", "required", [course("MATH 007", "Differential Equations", "微分方程", 4.0)]),
    requirement("phys-1", "Physics I", "物理 I", "required", [course("PHYS 008A", "Physics for Scientists and Engineers I: Mechanics", "理工物理 I：力学", 5.0)]),
    requirement("phys-2", "Physics II", "物理 II", "required", [course("PHYS 008B", "Physics for Scientists and Engineers II", "理工物理 II", 5.0)]),
    requirement("phys-3", "Physics III", "物理 III", "required", [course("PHYS 008C", "Physics for Scientists and Engineers III", "理工物理 III", 5.0)]),
    requirement("chem-1", "General chemistry", "普通化学", "required", [course("CHEM 001A", "General Chemistry and Chemical Analysis I", "普通化学 I", 5.0)]),
    requirement("prog", "Programming for engineers", "工程程序设计", "strongly_recommended", [course("CS 002", "Fundamentals of Computer Science I", "计算机科学基础 I", 4.0)]),
]
ARTICULATION[("pcc", "mechanical-engineering")] = [
    item for item in ARTICULATION[("pcc", "electrical-engineering")] if item["id"] != "prog"
] + [
    requirement("statics", "Statics", "静力学", "strongly_recommended", [course("ENGR 012", "Statics", "静力学", 3.0)]),
]

ARTICULATION[("ivc", "electrical-engineering")] = [
    requirement("calc-1", "Calculus I", "微积分 I", "required", [course("MATH 3A", "Analytic Geometry and Calculus I", "解析几何与微积分 I", 5.0)]),
    requirement("calc-2", "Calculus II", "微积分 II", "required", [course("MATH 3B", "Analytic Geometry and Calculus II", "解析几何与微积分 II", 5.0)]),
    requirement("calc-3", "Multivariable calculus", "多元微积分", "required", [course("MATH 4A", "Analytic Geometry and Calculus III", "解析几何与微积分 III", 5.0)]),
    requirement("linear", "Linear algebra", "线性代数", "required", [course("MATH 26", "Introduction to Linear Algebra", "线性代数导论", 4.0)]),
    requirement("de", "Differential equations", "微分方程", "required", [course("MATH 24", "Elementary Differential Equations", "微分方程", 4.0)]),
    requirement("phys-1", "Physics I", "物理 I", "required", [course("PHYS 4A", "General Physics", "普通物理 I", 4.0)]),
    requirement("phys-2", "Physics II", "物理 II", "required", [course("PHYS 4B", "General Physics", "普通物理 II", 4.0)]),
    requirement("phys-3", "Physics III", "物理 III", "required", [course("PHYS 4C", "General Physics", "普通物理 III", 4.0)]),
    requirement("chem-1", "General chemistry", "普通化学", "required", [course("CHEM 1A", "General Chemistry I", "普通化学 I", 5.0)]),
    requirement("prog", "Programming for engineers", "工程程序设计", "strongly_recommended", [course("CS 36", "C Programming", "C 程序设计", 3.0)]),
]
ARTICULATION[("ivc", "mechanical-engineering")] = [
    item for item in ARTICULATION[("ivc", "electrical-engineering")] if item["id"] != "prog"
] + [
    requirement("statics", "Statics", "静力学", "strongly_recommended", [course("ENGR 21", "Statics", "静力学", 3.0)]),
]


CAL_GETC_AREAS: list[CalGetcArea] = [
    {"id": "1A", "code": "1A", "title": L("English Composition", "英文写作"), "semester_units": 3, "quarter_units": 4, "course_count": 1, "counts_toward_eleven": True, "citation": CAL_GETC},
    {"id": "1B", "code": "1B", "title": L("Critical Thinking and Composition", "批判性思维与写作"), "semester_units": 3, "quarter_units": 4, "course_count": 1, "counts_toward_eleven": True, "citation": CAL_GETC},
    {"id": "1C", "code": "1C", "title": L("Oral Communication", "口语交流"), "semester_units": 3, "quarter_units": 4, "course_count": 1, "counts_toward_eleven": True, "citation": CAL_GETC},
    {"id": "2", "code": "2", "title": L("Mathematical Concepts and Quantitative Reasoning", "数学概念与定量推理"), "semester_units": 3, "quarter_units": 4, "course_count": 1, "counts_toward_eleven": True, "citation": CAL_GETC},
    {"id": "3A", "code": "3A", "title": L("Arts", "艺术"), "semester_units": 3, "quarter_units": 4, "course_count": 1, "counts_toward_eleven": True, "citation": CAL_GETC},
    {"id": "3B", "code": "3B", "title": L("Humanities", "人文学科"), "semester_units": 3, "quarter_units": 4, "course_count": 1, "counts_toward_eleven": True, "citation": CAL_GETC},
    {"id": "4A", "code": "4", "title": L("Social and Behavioral Sciences (course 1)", "社会与行为科学（第一门）"), "semester_units": 3, "quarter_units": 4, "course_count": 1, "counts_toward_eleven": True, "citation": CAL_GETC},
    {"id": "4B", "code": "4", "title": L("Social and Behavioral Sciences (course 2)", "社会与行为科学（第二门）"), "semester_units": 3, "quarter_units": 4, "course_count": 1, "counts_toward_eleven": True, "citation": CAL_GETC},
    {"id": "5A", "code": "5A", "title": L("Physical Science", "物理科学"), "semester_units": 3, "quarter_units": 4, "course_count": 1, "counts_toward_eleven": True, "citation": CAL_GETC},
    {"id": "5B", "code": "5B", "title": L("Biological Science", "生物科学"), "semester_units": 3, "quarter_units": 4, "course_count": 1, "counts_toward_eleven": True, "citation": CAL_GETC},
    {"id": "5C", "code": "5C", "title": L("Laboratory", "实验"), "semester_units": 1, "quarter_units": 1, "course_count": 0, "counts_toward_eleven": False, "citation": CAL_GETC},
    {"id": "6", "code": "6", "title": L("Ethnic Studies", "族裔研究"), "semester_units": 3, "quarter_units": 4, "course_count": 1, "counts_toward_eleven": True, "citation": CAL_GETC},
]


TAG_RULES: dict[str, TagCampusRule] = {
    "uc-berkeley": {
        "campus_id": "uc-berkeley",
        "participates": False,
        "default_gpa_floor": None,
        "major_gpa_floors": {},
        "excluded_majors": [],
        "exclusion_notes": {},
        "citation": TAG,
    },
    "ucla": {
        "campus_id": "ucla",
        "participates": False,
        "default_gpa_floor": None,
        "major_gpa_floors": {},
        "excluded_majors": [],
        "exclusion_notes": {},
        "citation": TAG,
    },
    "ucsd": {
        "campus_id": "ucsd",
        "participates": False,
        "default_gpa_floor": None,
        "major_gpa_floors": {},
        "excluded_majors": [],
        "exclusion_notes": {},
        "citation": TAG,
    },
    "sjsu": {
        "campus_id": "sjsu",
        "participates": False,
        "default_gpa_floor": None,
        "major_gpa_floors": {},
        "excluded_majors": [],
        "exclusion_notes": {},
        "citation": TAG,
    },
    "cal-poly-slo": {
        "campus_id": "cal-poly-slo",
        "participates": False,
        "default_gpa_floor": None,
        "major_gpa_floors": {},
        "excluded_majors": [],
        "exclusion_notes": {},
        "citation": TAG,
    },
    "uc-davis": {
        "campus_id": "uc-davis",
        "participates": True,
        "default_gpa_floor": 3.2,
        "major_gpa_floors": {
            "computer-science": 3.5,
            "data-science": 3.2,
            "economics": 3.2,
            "electrical-engineering": 3.5,
            "mechanical-engineering": 3.5,
        },
        "excluded_majors": ["computer-science", "data-science"],
        "exclusion_notes": {
            "computer-science": L(
                "UC Davis Computer Science is not available through TAG. Apply in the regular UC filing period.",
                "加州大学戴维斯分校计算机科学不参加 TAG。请在常规 UC 申请期内递交。",
            ),
            "data-science": L(
                "UC Davis Data Science is not available through TAG. Apply in the regular UC filing period.",
                "加州大学戴维斯分校数据科学不参加 TAG。请在常规 UC 申请期内递交。",
            ),
        },
        "citation": TAG_MATRIX,
    },
    "uc-irvine": {
        "campus_id": "uc-irvine",
        "participates": True,
        "default_gpa_floor": 3.4,
        "major_gpa_floors": {
            "computer-science": 3.4,
            "data-science": 3.4,
            "economics": 3.4,
            "electrical-engineering": 3.4,
            "mechanical-engineering": 3.4,
        },
        "excluded_majors": ["computer-science"],
        "exclusion_notes": {
            "computer-science": L(
                "UC Irvine Donald Bren School of Information and Computer Sciences majors, including Computer Science, do not offer TAG.",
                "加州大学欧文分校唐纳德·布伦信息与计算机学院专业（含计算机科学）不提供 TAG。",
            ),
        },
        "citation": TAG_MATRIX,
    },
    "uc-merced": {
        "campus_id": "uc-merced",
        "participates": True,
        "default_gpa_floor": 2.8,
        "major_gpa_floors": {
            "computer-science": 3.0,
            "data-science": 2.9,
            "economics": 2.8,
            "electrical-engineering": 3.0,
            "mechanical-engineering": 3.0,
        },
        "excluded_majors": [],
        "exclusion_notes": {},
        "citation": TAG_MATRIX,
    },
    "uc-riverside": {
        "campus_id": "uc-riverside",
        "participates": True,
        "default_gpa_floor": 2.8,
        "major_gpa_floors": {
            "computer-science": 3.6,
            "data-science": 3.0,
            "economics": 2.8,
            "electrical-engineering": 3.0,
            "mechanical-engineering": 3.1,
        },
        "excluded_majors": [],
        "exclusion_notes": {},
        "citation": TAG_MATRIX,
    },
    "ucsb": {
        "campus_id": "ucsb",
        "participates": True,
        "default_gpa_floor": 3.4,
        "major_gpa_floors": {
            "computer-science": 3.4,
            "data-science": 3.4,
            "economics": 3.4,
            "electrical-engineering": 3.4,
            "mechanical-engineering": 3.4,
        },
        "excluded_majors": ["computer-science", "electrical-engineering", "mechanical-engineering"],
        "exclusion_notes": {
            "computer-science": L(
                "UCSB College of Engineering majors, including Computer Science, do not offer TAG.",
                "加州大学圣塔芭芭拉分校工程学院专业（含计算机科学）不提供 TAG。",
            ),
            "electrical-engineering": L(
                "UCSB College of Engineering majors do not offer TAG.",
                "加州大学圣塔芭芭拉分校工程学院专业不提供 TAG。",
            ),
            "mechanical-engineering": L(
                "UCSB College of Engineering majors do not offer TAG.",
                "加州大学圣塔芭芭拉分校工程学院专业不提供 TAG。",
            ),
        },
        "citation": TAG_MATRIX,
    },
    "ucsc": {
        "campus_id": "ucsc",
        "participates": True,
        "default_gpa_floor": 3.0,
        "major_gpa_floors": {
            "computer-science": 3.0,
            "data-science": 3.0,
            "economics": 3.0,
            "electrical-engineering": 3.0,
            "mechanical-engineering": 3.0,
        },
        "excluded_majors": ["computer-science"],
        "exclusion_notes": {
            "computer-science": L(
                "UC Santa Cruz Computer Science B.A. and B.S. do not offer TAG.",
                "加州大学圣克鲁兹分校计算机科学学士（B.A. 与 B.S.）不提供 TAG。",
            ),
        },
        "citation": TAG_MATRIX,
    },
}


def college_by_id(cc_id: str) -> CollegeRecord | None:
    return next((item for item in COMMUNITY_COLLEGES if item["id"] == cc_id), None)


def campus_by_id(campus_id: str) -> CampusRecord | None:
    return next((item for item in CAMPUSES if item["id"] == campus_id), None)


def major_by_slug(slug: str) -> MajorRecord | None:
    return next((item for item in MAJORS if item["slug"] == slug), None)


def articulation_for(cc_id: str, major_slug: str) -> list[MajorPrepRequirement]:
    return list(ARTICULATION.get((cc_id, major_slug), []))


def semester_units(units: float, unit_system: UnitSystem) -> float:
    if unit_system == "quarter":
        return units * 2.0 / 3.0
    return units


def native_unit_target(unit_system: UnitSystem, semester_target: float) -> float:
    if unit_system == "quarter":
        return semester_target * 1.5
    return semester_target

