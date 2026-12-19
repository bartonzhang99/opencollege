from src.schemas.api import CcTransferProfile, TransferPathway
from src.services.billing import BillingService
from src.services.transfer_eligibility import TransferEligibilityService
from src.data.catalog import PATHWAYS


def test_billing_lists_three_locked_plans() -> None:
    plans = BillingService().list_plans()
    assert [plan.id for plan in plans] == ["free", "monthly", "cycle"]
    assert plans[1].priceUsd == 19
    assert plans[2].priceUsd == 99


def test_transfer_auditor_flags_missing_courses_and_units() -> None:
    pathway = PATHWAYS[0]
    profile = CcTransferProfile(
        track="cc_transfer",
        collegeId="de-anza",
        gpa=3.5,
        majorGpa=3.6,
        completedUnits=42,
        completedCourseCodes=["MATH 1A"],
        intendedMajor="computer-science",
        targetSchoolIds=["uc-berkeley"],
    )
    findings = TransferEligibilityService().audit(profile, pathway)
    by_id = {item.id: item for item in findings}
    assert by_id["units"].status == "gap"
    assert by_id["courses"].status == "gap"
    assert by_id["gpa-floor"].status == "met"
    assert by_id["tag"].status == "gap"


def test_transfer_auditor_marks_tag_watch_when_campus_participates() -> None:
    pathway = next(item for item in PATHWAYS if item.tagEligible)
    profile = CcTransferProfile(
        track="cc_transfer",
        collegeId=pathway.collegeId,
        gpa=3.4,
        majorGpa=3.5,
        completedUnits=60,
        completedCourseCodes=[course.code for course in pathway.requiredCourses],
        intendedMajor=pathway.majorId,
        targetSchoolIds=[pathway.universityId],
    )
    findings = TransferEligibilityService().audit(profile, pathway)
    by_id = {item.id: item for item in findings}
    assert by_id["units"].status == "met"
    assert by_id["courses"].status == "met"
    assert by_id["tag"].status == "met"
    assert isinstance(pathway, TransferPathway)
