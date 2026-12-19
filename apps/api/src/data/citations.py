from src.schemas.api import SourceCitation

CYCLE = "Fall 2028"
VERIFIED = "2026-12-15"


def cite(source_name: str, url: str, snippet: str) -> SourceCitation:
    return SourceCitation(
        sourceName=source_name,
        sourceUrl=url,
        cycleYear=CYCLE,
        lastVerified=VERIFIED,
        snippet=snippet,
    )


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
    "https://admission.universityofcalifornia.edu/admission-requirements/transfer-requirements/cal-getc/",
    "Cal-GETC is the singular general education pathway for California community college transfer to UC and CSU.",
)
TAG = cite(
    "UC Transfer Admission Guarantee",
    "https://admission.universityofcalifornia.edu/admission-requirements/transfer-requirements/uc-transfer-programs/transfer-admission-guarantee-tag.html",
    "TAG is available at participating UC campuses. UC Berkeley, UCLA, and UC San Diego do not participate in TAG.",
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
BERKELEY = cite(
    "UC Berkeley Office of Undergraduate Admissions",
    "https://admissions.berkeley.edu/apply-to-berkeley/",
    "First-year and transfer applicants apply to UC Berkeley through the University of California application.",
)
UCLA = cite(
    "UCLA Undergraduate Admission",
    "https://admission.ucla.edu/apply",
    "UCLA first-year and transfer applicants apply through the University of California application.",
)
UCSD = cite(
    "UC San Diego Admissions",
    "https://admissions.ucsd.edu/",
    "UC San Diego first-year and transfer applicants apply through the University of California application.",
)
UCDAVIS = cite(
    "UC Davis Undergraduate Admissions",
    "https://www.ucdavis.edu/admissions",
    "UC Davis participates in the Transfer Admission Guarantee for eligible California community college students.",
)
STANFORD = cite(
    "Stanford Undergraduate Admission",
    "https://admission.stanford.edu/apply/",
    "Stanford first-year applicants may apply Restrictive Early Action or Regular Decision.",
)
MIT = cite(
    "MIT Admissions",
    "https://mitadmissions.org/apply/",
    "MIT first-year applicants may apply Early Action or Regular Action.",
)
CMU = cite(
    "Carnegie Mellon Undergraduate Admission",
    "https://www.cmu.edu/admission/admission",
    "Carnegie Mellon offers Early Decision and Regular Decision plans for first-year applicants.",
)
NYU = cite(
    "NYU Undergraduate Admissions",
    "https://www.nyu.edu/admissions/undergraduate-admissions.html",
    "NYU offers Early Decision I, Early Decision II, and Regular Decision.",
)
UMICH = cite(
    "University of Michigan Office of Undergraduate Admissions",
    "https://admissions.umich.edu/apply",
    "Michigan first-year applicants may apply Early Action or Regular Decision.",
)
DEANZA = cite(
    "De Anza College",
    "https://www.deanza.edu/",
    "De Anza College publishes UC and CSU transfer planning resources for Foothill-De Anza students.",
)
SMC = cite(
    "Santa Monica College",
    "https://www.smc.edu/",
    "Santa Monica College publishes transfer center guidance for UC and CSU applicants.",
)
DVC = cite(
    "Diablo Valley College",
    "https://www.dvc.edu/",
    "Diablo Valley College publishes transfer counseling resources for UC and CSU pathways.",
)
