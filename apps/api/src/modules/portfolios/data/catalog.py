"""Friendly portfolio names, tiers, and step classification.

Step copy for deadlines still comes from the application-plan catalog.
This module only decides how those steps are grouped and paced.
"""

from __future__ import annotations

from typing import TypedDict

from src.modules.application_plan.data.plan_catalog import SchoolRecord, major_by_slug
from src.modules.application_plan.dtos.plan import Pathway
from src.modules.portfolios.dtos.portfolio import Scope, Stage, Tier

BAY_AREA_CSU = frozenset({"sjsu", "cal-poly-slo"})
REACH_IDS = frozenset({"uc-berkeley", "ucla", "ucsd", "stanford", "mit", "cmu", "nyu"})

STAGE_LABELS: dict[Stage, tuple[str, str]] = {
    "academics": ("Academics & Courses", "学业与课程"),
    "materials": ("Shared Materials", "共用材料"),
    "specifics": ("School Specifics", "院校专项"),
    "submit": ("Submit", "提交申请"),
}

HERO_LABELS: dict[str, tuple[str, str]] = {
    "getting_started": ("Getting Started", "刚刚起步"),
    "making_progress": ("Making Progress", "稳步推进"),
    "strong_momentum": ("Strong Momentum", "势头很好"),
    "ready_to_submit": ("Ready to Submit", "可以提交"),
}

SCHOOL_STATUS_LABELS: dict[str, tuple[str, str]] = {
    "just_starting": ("Just Starting", "刚刚开始"),
    "in_progress": ("In Progress", "进行中"),
    "almost_ready": ("Almost Ready", "即将就绪"),
    "ready": ("Ready to Submit", "可以提交"),
}

MINUTES_BY_KEY: dict[str, int] = {
    "english-test": 45,
    "transcripts": 20,
    "uc-piqs": 45,
    "common-app-essay": 40,
    "recommendations": 15,
    "assist-review": 25,
    "cal-getc": 30,
    "major-prep": 40,
    "transfer-units": 15,
    "uc-transfer-piqs": 40,
    "financial-docs": 30,
    "i20": 15,
    "visa": 40,
    "berkeley-cs-sequence": 20,
}

class StarterPortfolio(TypedDict):
    name_en: str
    name_zh: str
    pathway: Pathway
    entry_term: str
    major_slug: str
    cc_id: str | None
    school_ids: list[str]


STARTER_PORTFOLIOS: tuple[StarterPortfolio, ...] = (
    {
        "name_en": "UC CS Transfer",
        "name_zh": "UC 计算机转学",
        "pathway": "ca_cc_transfer",
        "entry_term": "Fall 2028",
        "major_slug": "computer-science",
        "cc_id": "de-anza",
        "school_ids": ["uc-berkeley", "ucla", "ucsd", "uc-davis"],
    },
    {
        "name_en": "Private CS Reach",
        "name_zh": "私立计算机冲刺",
        "pathway": "direct_undergrad",
        "entry_term": "Fall 2028",
        "major_slug": "computer-science",
        "cc_id": None,
        "school_ids": ["stanford", "mit", "cmu"],
    },
    {
        "name_en": "CSU Bay Area Safety",
        "name_zh": "CSU 湾区保底",
        "pathway": "ca_cc_transfer",
        "entry_term": "Fall 2028",
        "major_slug": "computer-science",
        "cc_id": "de-anza",
        "school_ids": ["sjsu", "cal-poly-slo"],
    },
)


def text(en: str, zh: str) -> tuple[str, str]:
    return en, zh


def major_labels(major_slug: str) -> tuple[str, str]:
    if major_slug == "computer-science":
        return "CS", "计算机"
    major = major_by_slug(major_slug)
    if major is None:
        return major_slug, major_slug
    return major["name"]["en"], major["name"]["zh_Hans"]


def portfolio_names(kind: str, school_ids: list[str], pathway: str, major_slug: str) -> tuple[str, str]:
    major_en, major_zh = major_labels(major_slug)
    if kind == "uc" and pathway == "ca_cc_transfer":
        return f"UC {major_en} Transfer", f"UC {major_zh}转学"
    if kind == "uc":
        return f"UC {major_en}", f"UC {major_zh}"
    if kind == "private":
        return f"Private {major_en} Reach", f"私立{major_zh}冲刺"
    if school_ids and set(school_ids) <= BAY_AREA_CSU:
        return "CSU Bay Area Safety", "CSU 湾区保底"
    return f"CSU {major_en} Safety", f"CSU {major_zh}保底"


def tier_for(school: SchoolRecord) -> Tier:
    if school["kind"] == "csu":
        return "safety"
    if school["id"] in REACH_IDS or school["kind"] == "private":
        return "reach"
    return "match"


def highlight_for(school: SchoolRecord, tier: Tier) -> tuple[str, str]:
    if school["tag_participates"]:
        return "TAG campus", "TAG 校区"
    if tier == "reach":
        return "Reach", "冲刺"
    if tier == "safety":
        return "Safety", "保底"
    return "Match", "匹配"


def minutes_for(template_key: str | None) -> int:
    if template_key is None:
        return 20
    if template_key in MINUTES_BY_KEY:
        return MINUTES_BY_KEY[template_key]
    if template_key.startswith("tag-"):
        return 20
    if template_key.startswith("assist-"):
        return 20
    if template_key.startswith("supplement-"):
        return 40
    if template_key.startswith("apply-"):
        return 35
    if template_key.startswith("early-"):
        return 30
    if template_key.startswith("rd-"):
        return 35
    return 20


def classify(template_key: str | None, school_id: str | None) -> tuple[Stage, Scope]:
    key = template_key or ""
    if school_id is None:
        if key in {"assist-review", "cal-getc", "major-prep", "transfer-units"}:
            return "academics", "shared"
        if key in {"financial-docs", "i20", "visa"}:
            return "submit", "submission"
        return "materials", "shared"
    if key.startswith("assist-") or key == "berkeley-cs-sequence":
        return "academics", "school"
    if key.startswith("tag-") or key.startswith("supplement-"):
        return "specifics", "school"
    return "submit", "submission"


def skip_template(template_key: str | None) -> bool:
    # Per-campus TAG steps already cover this shared reminder.
    return template_key == "uc-tag"
