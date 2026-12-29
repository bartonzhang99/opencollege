import pytest
from httpx import AsyncClient

REGISTER_PAYLOAD = {
    "email": "transfer@example.com",
    "password": "correct-horse",
    "display_name": "Ari",
    "preferred_locale": "en",
}


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def register(client: AsyncClient, **overrides: object) -> dict:
    payload = {**REGISTER_PAYLOAD, **overrides}
    response = await client.post("/api/auth/register", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def progress_payload(**overrides: object) -> dict:
    payload: dict[str, object] = {
        "cc_id": "de-anza",
        "major_slug": "computer-science",
        "target_school_ids": ["uc-berkeley", "uc-davis", "uc-irvine", "uc-riverside"],
        "current_gpa": 3.45,
        "completed_transferable_units": 50,
        "course_statuses": {
            "cs-prog-1": {"status": "completed", "grade": "A"},
            "calc-1": {"status": "in_progress"},
        },
        "cal_getc_statuses": {
            "1A": {"status": "completed"},
            "1B": {"status": "completed"},
            "2": {"status": "completed"},
        },
    }
    payload.update(overrides)
    return payload


@pytest.mark.asyncio
async def test_options_include_feeder_colleges_majors_campuses_and_cal_getc(client: AsyncClient) -> None:
    response = await client.get("/api/transfer-tracker/options")
    assert response.status_code == 200
    body = response.json()
    college_ids = {item["id"] for item in body["community_colleges"]}
    assert college_ids == {"de-anza", "foothill", "smc", "dvc", "pcc", "ivc"}
    de_anza = next(item for item in body["community_colleges"] if item["id"] == "de-anza")
    smc = next(item for item in body["community_colleges"] if item["id"] == "smc")
    assert de_anza["unit_system"] == "quarter"
    assert smc["unit_system"] == "semester"
    major_slugs = {item["slug"] for item in body["majors"]}
    assert {"computer-science", "data-science", "economics", "electrical-engineering", "mechanical-engineering"} <= major_slugs
    campus_ids = {item["id"] for item in body["campuses"]}
    assert {"uc-berkeley", "ucla", "ucsd", "uc-davis", "uc-irvine", "ucsb", "ucsc", "uc-riverside", "sjsu", "cal-poly-slo"} <= campus_ids
    area_ids = {item["id"] for item in body["cal_getc_areas"]}
    assert {"1A", "1B", "1C", "2", "3A", "3B", "4A", "4B", "5A", "5B", "5C", "6"} <= area_ids
    assert body["cal_getc_areas"][0]["title"]["zh-Hans"]
    assert any(item["sourceUrl"].startswith("https://assist.org") or "cal-getc" in item["sourceUrl"] for item in body["citations"])


@pytest.mark.asyncio
async def test_plan_maps_de_anza_cs_articulation(client: AsyncClient) -> None:
    response = await client.get(
        "/api/transfer-tracker/plan",
        params={"cc_id": "de-anza", "major": "computer-science", "target_schools": "uc-berkeley,uc-davis"},
    )
    assert response.status_code == 200
    body = response.json()
    codes = {course["code"] for item in body["major_prep"] for course in item["courses"]}
    assert {"CIS 22A", "CIS 22B", "CIS 22C", "MATH 1A", "MATH 1B", "MATH 1C", "MATH 1D", "MATH 2A", "MATH 2B"} <= codes
    assert body["unit_system"] == "quarter"
    assert body["metrics"]["transferable_units_target"] == 60
    assert body["metrics"]["transferable_units_target_native"] == 90
    # No record has been matched to its agreement yet, and the student has to see that.
    assert {item["citation"]["agreementStatus"] for item in body["major_prep"]} == {"unverified"}


@pytest.mark.asyncio
async def test_plan_maps_smc_and_dvc_course_codes(client: AsyncClient) -> None:
    smc = await client.get(
        "/api/transfer-tracker/plan",
        params={"cc_id": "smc", "major": "computer-science", "target_schools": "ucla"},
    )
    dvc = await client.get(
        "/api/transfer-tracker/plan",
        params={"cc_id": "dvc", "major": "computer-science", "target_schools": "ucsd"},
    )
    assert smc.status_code == 200
    assert dvc.status_code == 200
    smc_codes = {course["code"] for item in smc.json()["major_prep"] for course in item["courses"]}
    dvc_codes = {course["code"] for item in dvc.json()["major_prep"] for course in item["courses"]}
    assert {"CS 20A", "CS 20B", "MATH 7", "MATH 8", "MATH 11", "MATH 13", "MATH 15"} <= smc_codes
    assert {"COMSC 165", "COMSC 200", "COMSC 210", "MATH 192", "MATH 193", "MATH 194", "MATH 292"} <= dvc_codes
    assert smc.json()["unit_system"] == "semester"


@pytest.mark.asyncio
async def test_cal_getc_progress_math_counts_eleven_courses(client: AsyncClient) -> None:
    saved = await client.put(
        "/api/transfer-tracker/progress",
        json=progress_payload(
            cal_getc_statuses={
                "1A": {"status": "completed"},
                "1B": {"status": "completed"},
                "1C": {"status": "in_progress"},
                "2": {"status": "completed"},
                "5C": {"status": "completed"},
            }
        ),
    )
    assert saved.status_code == 200, saved.text
    metrics = saved.json()["metrics"]
    assert metrics["cal_getc_total"] == 11
    assert metrics["cal_getc_completed"] == 3
    assert metrics["cal_getc_lab_completed"] is True
    assert saved.json()["english_completed_count"] == 2
    assert saved.json()["math_completed"] is True


@pytest.mark.asyncio
async def test_tag_non_participating_ucs_are_not_offered(client: AsyncClient) -> None:
    response = await client.get(
        "/api/transfer-tracker/plan",
        params={
            "cc_id": "smc",
            "major": "economics",
            "target_schools": "uc-berkeley,ucla,ucsd,sjsu",
        },
    )
    assert response.status_code == 200
    statuses = {item["campus_id"]: item["status"] for item in response.json()["tag_evaluations"]}
    assert statuses == {
        "uc-berkeley": "not_offered",
        "ucla": "not_offered",
        "ucsd": "not_offered",
        "sjsu": "not_offered",
    }
    berkeley = next(item for item in response.json()["tag_evaluations"] if item["campus_id"] == "uc-berkeley")
    assert berkeley["reasons"][0]["code"] == "tag_not_offered"
    assert berkeley["citation"]["sourceUrl"]


@pytest.mark.asyncio
async def test_tag_gpa_and_unit_thresholds(client: AsyncClient) -> None:
    low_gpa = await client.put(
        "/api/transfer-tracker/progress",
        json=progress_payload(
            major_slug="economics",
            target_school_ids=["uc-davis", "uc-riverside"],
            current_gpa=2.9,
            completed_transferable_units=50,
            cal_getc_statuses={"1A": {"status": "completed"}, "1B": {"status": "completed"}, "2": {"status": "completed"}},
        ),
    )
    assert low_gpa.status_code == 200, low_gpa.text
    davis = next(item for item in low_gpa.json()["tag_evaluations"] if item["campus_id"] == "uc-davis")
    riverside = next(item for item in low_gpa.json()["tag_evaluations"] if item["campus_id"] == "uc-riverside")
    assert davis["status"] == "not_eligible"
    assert any(reason["code"] == "tag_gpa_below_floor" for reason in davis["reasons"])
    assert riverside["gpa_floor"] == 2.8
    assert riverside["status"] in {"at_risk", "on_track", "eligible"}

    low_units = await client.put(
        "/api/transfer-tracker/progress",
        json=progress_payload(
            profile_id=low_gpa.json()["profile_id"],
            major_slug="economics",
            target_school_ids=["uc-riverside"],
            current_gpa=3.1,
            completed_transferable_units=20,
            cal_getc_statuses={"1A": {"status": "completed"}, "2": {"status": "completed"}},
        ),
    )
    assert low_units.status_code == 200, low_units.text
    ucr = low_units.json()["tag_evaluations"][0]
    assert ucr["status"] == "at_risk"
    assert any(reason["code"] == "tag_units_below_filing" for reason in ucr["reasons"])


@pytest.mark.asyncio
async def test_tag_major_exclusions_for_uci_and_ucd_cs(client: AsyncClient) -> None:
    response = await client.put(
        "/api/transfer-tracker/progress",
        json=progress_payload(
            major_slug="computer-science",
            target_school_ids=["uc-davis", "uc-irvine", "ucsb", "ucsc"],
            current_gpa=3.8,
            completed_transferable_units=80,
        ),
    )
    assert response.status_code == 200, response.text
    statuses = {item["campus_id"]: item["status"] for item in response.json()["tag_evaluations"]}
    assert statuses["uc-davis"] == "not_eligible"
    assert statuses["uc-irvine"] == "not_eligible"
    assert statuses["ucsb"] == "not_eligible"
    assert statuses["ucsc"] == "not_eligible"
    davis = next(item for item in response.json()["tag_evaluations"] if item["campus_id"] == "uc-davis")
    assert davis["reasons"][0]["code"] == "tag_major_excluded"


@pytest.mark.asyncio
async def test_anonymous_progress_persists_and_hydrates(client: AsyncClient) -> None:
    saved = await client.put("/api/transfer-tracker/progress", json=progress_payload())
    assert saved.status_code == 200, saved.text
    profile_id = saved.json()["profile_id"]
    assert profile_id
    loaded = await client.get("/api/transfer-tracker/plan", params={"profile_id": profile_id})
    assert loaded.status_code == 200
    body = loaded.json()
    assert body["profile_id"] == profile_id
    assert body["current_gpa"] == 3.45
    assert body["completed_transferable_units"] == 50
    assert body["course_statuses"]["cs-prog-1"]["status"] == "completed"
    assert body["metrics"]["major_prep_completed"] >= 1
    prog = next(item for item in body["major_prep"] if item["id"] == "cs-prog-1")
    assert prog["status"] == "completed"


@pytest.mark.asyncio
async def test_authenticated_progress_survives_profile_claim(client: AsyncClient) -> None:
    anonymous = await client.put("/api/transfer-tracker/progress", json=progress_payload(current_gpa=3.62))
    assert anonymous.status_code == 200, anonymous.text
    profile_id = anonymous.json()["profile_id"]

    session = await register(client, claim_profile_id=profile_id)
    headers = auth_header(session["access_token"])
    loaded = await client.get("/api/transfer-tracker/plan", headers=headers)
    assert loaded.status_code == 200, loaded.text
    assert loaded.json()["profile_id"] == profile_id
    assert loaded.json()["current_gpa"] == 3.62

    updated = await client.put(
        "/api/transfer-tracker/progress",
        headers=headers,
        json=progress_payload(profile_id=profile_id, current_gpa=3.7, completed_transferable_units=62),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["current_gpa"] == 3.7

    again = await client.get("/api/transfer-tracker/plan", headers=headers)
    assert again.json()["completed_transferable_units"] == 62


@pytest.mark.asyncio
async def test_invalid_college_returns_400(client: AsyncClient) -> None:
    response = await client.get("/api/transfer-tracker/plan", params={"cc_id": "not-a-college"})
    assert response.status_code == 400
