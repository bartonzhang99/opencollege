from kb_pipeline.models import SourceRecord

SOURCES: list[SourceRecord] = [
    SourceRecord(
        id="uc-apply",
        name="UC freshman application",
        url="https://admission.universityofcalifornia.edu/how-to-apply/applying-as-a-freshman/",
        cycle_year="Fall 2028",
        kind="admissions",
    ),
    SourceRecord(
        id="uc-transfer",
        name="UC transfer requirements",
        url="https://admission.universityofcalifornia.edu/admission-requirements/transfer-requirements/",
        cycle_year="Fall 2028",
        kind="admissions",
    ),
    SourceRecord(
        id="cal-getc",
        name="Cal-GETC",
        url="https://admission.universityofcalifornia.edu/admission-requirements/transfer-requirements/cal-getc/",
        cycle_year="Fall 2028",
        kind="admissions",
    ),
    SourceRecord(
        id="tag",
        name="UC TAG",
        url="https://admission.universityofcalifornia.edu/admission-requirements/transfer-requirements/uc-transfer-programs/transfer-admission-guarantee-tag.html",
        cycle_year="Fall 2028",
        kind="admissions",
    ),
    SourceRecord(
        id="assist",
        name="ASSIST.org",
        url="https://assist.org/",
        cycle_year="Fall 2028",
        kind="assist",
    ),
    SourceRecord(
        id="berkeley",
        name="UC Berkeley admissions",
        url="https://admissions.berkeley.edu/apply-to-berkeley/",
        cycle_year="Fall 2028",
        kind="admissions",
    ),
    SourceRecord(
        id="stanford",
        name="Stanford admission",
        url="https://admission.stanford.edu/apply/",
        cycle_year="Fall 2028",
        kind="admissions",
    ),
    SourceRecord(
        id="mit",
        name="MIT admissions",
        url="https://mitadmissions.org/apply/",
        cycle_year="Fall 2028",
        kind="admissions",
    ),
    SourceRecord(
        id="ipeds",
        name="IPEDS College Navigator",
        url="https://nces.ed.gov/collegenavigator/",
        cycle_year="Fall 2028",
        kind="ipeds",
    ),
    SourceRecord(
        id="cds-berkeley",
        name="UC Berkeley Common Data Set",
        url="https://opa.berkeley.edu/campus-data/common-data-set",
        cycle_year="Fall 2028",
        kind="cds",
    ),
]


def source_by_id(source_id: str) -> SourceRecord:
    for source in SOURCES:
        if source.id == source_id:
            return source
    raise KeyError(source_id)
