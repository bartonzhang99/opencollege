from src.data.citations import (
    ASSIST,
    BERKELEY,
    CAL_GETC,
    CMU,
    DEANZA,
    DVC,
    F1,
    MIT,
    NYU,
    SMC,
    STANFORD,
    TAG,
    UCLA,
    UCDAVIS,
    UCSD,
    UC_APPLY,
    UC_TRANSFER,
    UMICH,
    cite,
)
from src.schemas.api import (
    CourseRequirement,
    Deadline,
    InstitutionDetail,
    LocalizedText,
    Major,
    Requirement,
    SourceCitation,
    TransferPathway,
)


def L(en: str, zh: str) -> LocalizedText:
    return LocalizedText.model_validate({"en": en, "zh-Hans": zh})


def visa_checklist() -> list[Requirement]:
    items = [
        ("i20", "Receive Form I-20", "领取 I-20 表", "The school issues Form I-20 after you accept admission and show funding."),
        ("sevis", "Pay the SEVIS I-901 fee", "缴纳 SEVIS I-901 费用", "Pay the I-901 SEVIS fee before the visa interview."),
        ("ds160", "Complete DS-160", "填写 DS-160", "Submit the DS-160 nonimmigrant visa application."),
        ("interview", "Attend the visa interview", "参加签证面谈", "Bring the I-20, passport, SEVIS receipt, and financial documents."),
        ("travel", "Enter the United States", "入境美国", "F-1 students may enter up to 30 days before the program start date on the I-20."),
    ]
    return [
        Requirement(
            id=item_id,
            title=L(en, zh),
            detail=L(snippet, snippet),
            citation=F1,
        )
        for item_id, en, zh, snippet in items
    ]


def uc_deadlines(citation: SourceCitation) -> list[Deadline]:
    return [Deadline(plan="UC", date="2027-11-30", citation=citation)]


def course(
    code: str,
    en: str,
    zh: str,
    units: float,
    area: str,
    citation: SourceCitation,
) -> CourseRequirement:
    return CourseRequirement(
        code=code,
        title=L(en, zh),
        units=units,
        area=area,
        citation=citation,
    )


CS_DEANZA = [
    course("CIS 22A", "Beginning Programming Methodologies in C++", "C++ 程序设计入门", 4.5, "major", ASSIST),
    course("CIS 22B", "Intermediate Programming Methodologies in C++", "C++ 中级程序设计", 4.5, "major", ASSIST),
    course("CIS 22C", "Data Abstraction and Structures", "数据结构", 4.5, "major", ASSIST),
    course("MATH 1A", "Calculus I", "微积分 I", 5.0, "major", ASSIST),
    course("MATH 1B", "Calculus II", "微积分 II", 5.0, "major", ASSIST),
    course("MATH 1C", "Calculus III", "微积分 III", 5.0, "major", ASSIST),
    course("PHYS 4A", "Physics for Scientists and Engineers I", "理工物理 I", 6.0, "major", ASSIST),
]
CS_SMC = [
    course("CS 17", "C++ Programming", "C++ 程序设计", 4.0, "major", ASSIST),
    course("CS 18", "Data Structures in C++", "C++ 数据结构", 4.0, "major", ASSIST),
    course("MATH 7", "Calculus 1", "微积分 1", 5.0, "major", ASSIST),
    course("MATH 8", "Calculus 2", "微积分 2", 5.0, "major", ASSIST),
    course("PHYS 21", "Mechanics", "力学", 5.0, "major", ASSIST),
]
CS_DVC = [
    course("COMSC 110", "Introduction to Programming", "程序设计导论", 4.0, "major", ASSIST),
    course("COMSC 165", "Advanced Programming with C++", "C++ 高级程序设计", 4.0, "major", ASSIST),
    course("COMSC 210", "Program Design and Data Structures", "程序设计与数据结构", 4.0, "major", ASSIST),
    course("MATH 192", "Analytic Geometry and Calculus I", "解析几何与微积分 I", 5.0, "major", ASSIST),
    course("MATH 193", "Analytic Geometry and Calculus II", "解析几何与微积分 II", 5.0, "major", ASSIST),
    course("PHYS 130", "Physics for Scientists and Engineers A", "理工物理 A", 4.0, "major", ASSIST),
]
ECON_SMC = [
    course("ECON 1", "Principles of Microeconomics", "微观经济学原理", 3.0, "major", ASSIST),
    course("ECON 2", "Principles of Macroeconomics", "宏观经济学原理", 3.0, "major", ASSIST),
    course("MATH 7", "Calculus 1", "微积分 1", 5.0, "major", ASSIST),
    course("MATH 2", "Precalculus", "预备微积分", 5.0, "major", ASSIST),
]
ECON_DVC = [
    course("ECON 220", "Principles of Microeconomics", "微观经济学原理", 3.0, "major", ASSIST),
    course("ECON 221", "Principles of Macroeconomics", "宏观经济学原理", 3.0, "major", ASSIST),
    course("MATH 192", "Analytic Geometry and Calculus I", "解析几何与微积分 I", 5.0, "major", ASSIST),
]
DS_DVC = [
    course("MATH 192", "Analytic Geometry and Calculus I", "解析几何与微积分 I", 5.0, "major", ASSIST),
    course("MATH 193", "Analytic Geometry and Calculus II", "解析几何与微积分 II", 5.0, "major", ASSIST),
    course("COMSC 110", "Introduction to Programming", "程序设计导论", 4.0, "major", ASSIST),
    course("STAT 140", "Elementary Statistics", "初等统计", 4.0, "major", ASSIST),
]
DS_SMC = [
    course("MATH 7", "Calculus 1", "微积分 1", 5.0, "major", ASSIST),
    course("MATH 8", "Calculus 2", "微积分 2", 5.0, "major", ASSIST),
    course("CS 17", "C++ Programming", "C++ 程序设计", 4.0, "major", ASSIST),
    course("STAT 50", "Elementary Statistics", "初等统计", 4.0, "major", ASSIST),
]
CALGETC_CORE = [
    course("ENGL 1A", "English Composition", "英文写作", 3.0, "1A", CAL_GETC),
    course("ENGL 2", "Critical Thinking", "批判性思维", 3.0, "1B", CAL_GETC),
    course("COMM 1", "Public Speaking", "公共演讲", 3.0, "1C", CAL_GETC),
    course("MATH 1A", "Quantitative Reasoning", "定量推理", 3.0, "2", CAL_GETC),
]


def pathway(
    college_id: str,
    university_id: str,
    major_id: str,
    tag_eligible: bool,
    min_gpa: float,
    competitive: float,
    courses: list[CourseRequirement],
) -> TransferPathway:
    return TransferPathway(
        id=f"{college_id}__{university_id}__{major_id}",
        collegeId=college_id,
        universityId=university_id,
        majorId=major_id,
        tagEligible=tag_eligible,
        minTransferGpa=min_gpa,
        competitiveMajorGpa=competitive,
        requiredCourses=courses + CALGETC_CORE[:2],
        citation=ASSIST,
    )


MAJORS = [
    Major(id="computer-science", name=L("Computer Science", "计算机科学")),
    Major(id="economics", name=L("Economics", "经济学")),
    Major(id="data-science", name=L("Data Science", "数据科学")),
]


def university(
    *,
    school_id: str,
    name_en: str,
    name_zh: str,
    city: str,
    tuition: float,
    tag: bool,
    overview_en: str,
    overview_zh: str,
    aid_en: str,
    aid_zh: str,
    citation: SourceCitation,
    deadlines: list[Deadline],
    extra_requirements: list[Requirement],
) -> InstitutionDetail:
    return InstitutionDetail(
        id=school_id,
        slug=school_id,
        name=L(name_en, name_zh),
        kind="university",
        city=city,
        state="CA" if city in {"Berkeley", "Los Angeles", "San Diego", "Davis", "Stanford"} else city_state(city),
        tracks=["undergrad", "cc_transfer"] if school_id.startswith("uc") else ["undergrad"],
        tagParticipates=tag,
        overview=L(overview_en, overview_zh),
        internationalTuitionUsd=tuition,
        aidNote=L(aid_en, aid_zh),
        deadlines=deadlines,
        requirements=extra_requirements,
        visaChecklist=visa_checklist(),
        pathways=[],
        citations=[citation, UC_APPLY if school_id.startswith("uc") else citation, F1],
    )


def city_state(city: str) -> str:
    mapping = {
        "Cambridge": "MA",
        "Pittsburgh": "PA",
        "New York": "NY",
        "Ann Arbor": "MI",
        "Cupertino": "CA",
        "Santa Monica": "CA",
        "Pleasant Hill": "CA",
    }
    return mapping.get(city, "US")


INSTITUTIONS: list[InstitutionDetail] = [
    university(
        school_id="uc-berkeley",
        name_en="University of California, Berkeley",
        name_zh="加州大学伯克利分校",
        city="Berkeley",
        tuition=50328,
        tag=False,
        overview_en="Public research university. International first-year and transfer applicants use the UC application.",
        overview_zh="公立研究型大学。国际本科与转学生通过 UC 申请系统递交。",
        aid_en="Need-based aid for international students is limited. Plan for nonresident tuition.",
        aid_zh="国际学生基于需求的奖助有限，需按非本州学费规划。",
        citation=BERKELEY,
        deadlines=uc_deadlines(BERKELEY),
        extra_requirements=[
            Requirement(
                id="gpa",
                title=L("Academic record", "学业成绩"),
                detail=L("UC campuses review GPA in A-G courses. Competitive Berkeley applicants typically present a strong unweighted record.", "UC 审核 A-G 课程 GPA。伯克利竞争激烈，通常需要很强的成绩。"),
                citation=BERKELEY,
            ),
            Requirement(
                id="english",
                title=L("English proficiency", "英语能力"),
                detail=L("International applicants must meet UC English proficiency by exam or qualifying coursework.", "国际申请者须通过考试或合格课程满足 UC 英语要求。"),
                citation=UC_APPLY,
            ),
        ],
    ),
    university(
        school_id="ucla",
        name_en="University of California, Los Angeles",
        name_zh="加州大学洛杉矶分校",
        city="Los Angeles",
        tuition=49826,
        tag=False,
        overview_en="Public research university in Los Angeles. First-year and transfer admission use the UC application.",
        overview_zh="位于洛杉矶的公立研究型大学。本科与转学均使用 UC 申请。",
        aid_en="International students should budget for nonresident tuition. Campus scholarships are limited.",
        aid_zh="国际学生需按非本州学费做预算，校内奖学金有限。",
        citation=UCLA,
        deadlines=uc_deadlines(UCLA),
        extra_requirements=[
            Requirement(
                id="piq",
                title=L("Personal insight questions", "个人洞察问题"),
                detail=L("The UC application includes four personal insight questions of 350 words each.", "UC 申请包含四篇个人洞察问题，每篇 350 词。"),
                citation=UC_APPLY,
            )
        ],
    ),
    university(
        school_id="ucsd",
        name_en="University of California, San Diego",
        name_zh="加州大学圣地亚哥分校",
        city="San Diego",
        tuition=49647,
        tag=False,
        overview_en="Public research university. Strong engineering and data science transfer demand.",
        overview_zh="公立研究型大学。工程与数据科学转学竞争激烈。",
        aid_en="Nonresident tuition applies to international students.",
        aid_zh="国际学生适用非本州学费。",
        citation=UCSD,
        deadlines=uc_deadlines(UCSD),
        extra_requirements=[
            Requirement(
                id="major",
                title=L("Major preparation", "专业准备"),
                detail=L("Selective majors expect completed major preparation before transfer.", "热门专业通常要求转学前完成专业先修课。"),
                citation=UC_TRANSFER,
            )
        ],
    ),
    university(
        school_id="uc-davis",
        name_en="University of California, Davis",
        name_zh="加州大学戴维斯分校",
        city="Davis",
        tuition=49724,
        tag=True,
        overview_en="Public research university and a TAG campus for eligible California community college students.",
        overview_zh="公立研究型大学，符合条件的加州社区大学学生可申请 TAG。",
        aid_en="Nonresident tuition applies. TAG does not guarantee a specific major at every college.",
        aid_zh="适用非本州学费。TAG 并不保证进入每一个学院的特定专业。",
        citation=UCDAVIS,
        deadlines=uc_deadlines(UCDAVIS),
        extra_requirements=[
            Requirement(
                id="tag",
                title=L("TAG filing", "TAG 申请"),
                detail=L("TAG applications are filed in September, before the UC application in October and November.", "TAG 于 9 月提交，早于 10 至 11 月的 UC 申请。"),
                citation=TAG,
            )
        ],
    ),
    university(
        school_id="stanford",
        name_en="Stanford University",
        name_zh="斯坦福大学",
        city="Stanford",
        tuition=65127,
        tag=False,
        overview_en="Private research university. First-year applicants choose Restrictive Early Action or Regular Decision.",
        overview_zh="私立研究型大学。本科申请可选限制性提前或常规申请。",
        aid_en="Stanford meets the demonstrated need of admitted students, including international students.",
        aid_zh="斯坦福为录取学生（含国际学生）满足经评估的经济需求。",
        citation=STANFORD,
        deadlines=[
            Deadline(plan="REA", date="2027-11-01", citation=STANFORD),
            Deadline(plan="RD", date="2028-01-05", citation=STANFORD),
        ],
        extra_requirements=[
            Requirement(
                id="testing",
                title=L("Testing", "标化考试"),
                detail=L("Stanford publishes its current testing policy on the admission site for each cycle.", "斯坦福每个申请季在招生官网公布当年考试政策。"),
                citation=STANFORD,
            )
        ],
    ),
    university(
        school_id="mit",
        name_en="Massachusetts Institute of Technology",
        name_zh="麻省理工学院",
        city="Cambridge",
        tuition=62396,
        tag=False,
        overview_en="Private science and engineering university. First-year applicants use Early Action or Regular Action.",
        overview_zh="私立理工强校。本科申请分为 Early Action 与 Regular Action。",
        aid_en="MIT meets full demonstrated need and is need-blind for undergraduate admission.",
        aid_zh="MIT 满足全部经评估的经济需求，本科录取不考虑支付能力。",
        citation=MIT,
        deadlines=[
            Deadline(plan="EA", date="2027-11-01", citation=MIT),
            Deadline(plan="RD", date="2028-01-04", citation=MIT),
        ],
        extra_requirements=[
            Requirement(
                id="interviews",
                title=L("Interviews", "面试"),
                detail=L("MIT offers alumni interviews when available. An interview is not required for review.", "MIT 在有校友面试官时提供面试。没有面试不影响审核。"),
                citation=MIT,
            )
        ],
    ),
    university(
        school_id="cmu",
        name_en="Carnegie Mellon University",
        name_zh="卡内基梅隆大学",
        city="Pittsburgh",
        tuition=65492,
        tag=False,
        overview_en="Private university with college-specific admission, including Early Decision and Regular Decision.",
        overview_zh="私立大学，按学院录取，设 Early Decision 与 Regular Decision。",
        aid_en="International students should review college-specific aid notes. Merit aid is limited.",
        aid_zh="国际学生需查看各学院奖助说明。奖学金名额有限。",
        citation=CMU,
        deadlines=[
            Deadline(plan="ED", date="2027-11-01", citation=CMU),
            Deadline(plan="RD", date="2028-01-03", citation=CMU),
        ],
        extra_requirements=[
            Requirement(
                id="college",
                title=L("College selection", "学院选择"),
                detail=L("Applicants apply to a specific undergraduate college, such as Computer Science or Dietrich.", "申请者需选择具体本科学院，例如计算机学院或 Dietrich 学院。"),
                citation=CMU,
            )
        ],
    ),
    university(
        school_id="nyu",
        name_en="New York University",
        name_zh="纽约大学",
        city="New York",
        tuition=62996,
        tag=False,
        overview_en="Private university with Early Decision I, Early Decision II, and Regular Decision.",
        overview_zh="私立大学，设 ED I、ED II 与常规申请。",
        aid_en="Need-based aid for international students is limited. Review the NYU aid pages for the cycle.",
        aid_zh="国际学生基于需求的奖助有限，请查阅当季 NYU 奖助页面。",
        citation=NYU,
        deadlines=[
            Deadline(plan="ED", date="2027-11-01", citation=NYU),
            Deadline(plan="RD", date="2028-01-05", citation=NYU),
        ],
        extra_requirements=[
            Requirement(
                id="school",
                title=L("School or college", "学院"),
                detail=L("Applicants select a school, such as Arts and Science or Stern, on the Common Application.", "申请者在 Common App 选择学院，例如文理学院或 Stern。"),
                citation=NYU,
            )
        ],
    ),
    university(
        school_id="umich",
        name_en="University of Michigan",
        name_zh="密歇根大学安娜堡分校",
        city="Ann Arbor",
        tuition=63200,
        tag=False,
        overview_en="Public research university. First-year applicants may use Early Action or Regular Decision.",
        overview_zh="公立研究型大学。本科可申请 Early Action 或常规申请。",
        aid_en="Out-of-state and international students pay nonresident tuition. Aid is limited.",
        aid_zh="外州与国际学生缴纳非本州学费，奖助有限。",
        citation=UMICH,
        deadlines=[
            Deadline(plan="EA", date="2027-11-01", citation=UMICH),
            Deadline(plan="RD", date="2028-02-01", citation=UMICH),
        ],
        extra_requirements=[
            Requirement(
                id="essays",
                title=L("Essays", "文书"),
                detail=L("Michigan requires the Common Application essay and Michigan-specific short answers.", "密歇根要求 Common App 主文书及学校短文书。"),
                citation=UMICH,
            )
        ],
    ),
]


def college(
    school_id: str,
    name_en: str,
    name_zh: str,
    city: str,
    citation: SourceCitation,
) -> InstitutionDetail:
    return InstitutionDetail(
        id=school_id,
        slug=school_id,
        name=L(name_en, name_zh),
        kind="community_college",
        city=city,
        state="CA",
        tracks=["cc_transfer"],
        tagParticipates=False,
        overview=L(
            f"{name_en} is a California community college with UC transfer pathways documented on ASSIST.",
            f"{name_zh} 是加州社区大学，UC 转学路径可在 ASSIST 查阅。",
        ),
        internationalTuitionUsd=None,
        aidNote=L(
            "International students pay nonresident community college tuition. Confirm current per-unit rates with the college.",
            "国际学生缴纳社区大学非居民学费。请向学校确认当季每学分费用。",
        ),
        deadlines=[Deadline(plan="UC", date="2027-11-30", citation=UC_TRANSFER)],
        requirements=[
            Requirement(
                id="calgetc",
                title=L("Cal-GETC", "Cal-GETC"),
                detail=L("Complete Cal-GETC before transfer unless a campus catalog states a different rule.", "转学前完成 Cal-GETC，除非目标学校目录另有规定。"),
                citation=CAL_GETC,
            ),
            Requirement(
                id="units",
                title=L("Transferable units", "可转学分"),
                detail=L("UC transfer admission requires at least 60 semester units of UC-transferable credit.", "UC 转学录取要求至少 60 个 UC 可转学期学分。"),
                citation=UC_TRANSFER,
            ),
        ],
        visaChecklist=visa_checklist(),
        pathways=[],
        citations=[citation, ASSIST, CAL_GETC, TAG],
    )


INSTITUTIONS.extend(
    [
        college("de-anza", "De Anza College", "德安扎学院", "Cupertino", DEANZA),
        college("smc", "Santa Monica College", "圣莫尼卡学院", "Santa Monica", SMC),
        college("dvc", "Diablo Valley College", "迪亚波罗谷学院", "Pleasant Hill", DVC),
    ]
)

PATHWAYS: list[TransferPathway] = [
    pathway("de-anza", "uc-berkeley", "computer-science", False, 2.8, 3.85, CS_DEANZA),
    pathway("de-anza", "ucla", "computer-science", False, 2.8, 3.80, CS_DEANZA),
    pathway("de-anza", "ucsd", "computer-science", False, 2.8, 3.70, CS_DEANZA),
    pathway("de-anza", "uc-davis", "computer-science", True, 2.8, 3.40, CS_DEANZA),
    pathway("smc", "ucla", "economics", False, 2.8, 3.70, ECON_SMC),
    pathway("smc", "uc-berkeley", "economics", False, 2.8, 3.75, ECON_SMC),
    pathway("smc", "ucsd", "data-science", False, 2.8, 3.60, DS_SMC),
    pathway("smc", "uc-davis", "economics", True, 2.8, 3.30, ECON_SMC),
    pathway("dvc", "ucsd", "data-science", False, 2.8, 3.55, DS_DVC),
    pathway("dvc", "ucla", "computer-science", False, 2.8, 3.80, CS_DVC),
    pathway("dvc", "uc-davis", "economics", True, 2.8, 3.25, ECON_DVC),
    pathway("dvc", "uc-berkeley", "data-science", False, 2.8, 3.80, DS_DVC),
]


KB_SOURCES = [
    {"id": "uc-apply", "name": "UC freshman application", "url": str(UC_APPLY.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "uc-transfer", "name": "UC transfer requirements", "url": str(UC_TRANSFER.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "cal-getc", "name": "Cal-GETC", "url": str(CAL_GETC.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "tag", "name": "UC TAG", "url": str(TAG.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "assist", "name": "ASSIST.org", "url": "https://assist.org/", "cycleYear": "Fall 2028"},
    {"id": "berkeley", "name": "UC Berkeley admissions", "url": str(BERKELEY.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "ucla", "name": "UCLA admission", "url": str(UCLA.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "ucsd", "name": "UC San Diego admissions", "url": str(UCSD.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "ucdavis", "name": "UC Davis admissions", "url": str(UCDAVIS.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "stanford", "name": "Stanford admission", "url": str(STANFORD.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "mit", "name": "MIT admissions", "url": str(MIT.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "cmu", "name": "CMU admission", "url": str(CMU.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "nyu", "name": "NYU admissions", "url": str(NYU.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "umich", "name": "Michigan admissions", "url": str(UMICH.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "deanza", "name": "De Anza College", "url": str(DEANZA.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "smc", "name": "Santa Monica College", "url": str(SMC.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "dvc", "name": "Diablo Valley College", "url": str(DVC.sourceUrl), "cycleYear": "Fall 2028"},
    {"id": "f1", "name": "Study in the States", "url": str(F1.sourceUrl), "cycleYear": "Fall 2028"},
]
