import pytest
from httpx import AsyncClient


REGISTER_PAYLOAD = {
    "email": "plan@example.com",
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


def undergrad_setup(**overrides: object) -> dict:
    payload: dict[str, object] = {
        "pathway": "direct_undergrad",
        "entry_term": "Fall 2028",
        "major_slug": "computer-science",
        "target_school_ids": ["uc-berkeley", "stanford", "mit"],
    }
    payload.update(overrides)
    return payload


def transfer_setup(**overrides: object) -> dict:
    payload: dict[str, object] = {
        "pathway": "ca_cc_transfer",
        "entry_term": "Fall 2028",
        "major_slug": "computer-science",
        "target_school_ids": ["uc-davis", "uc-berkeley", "sjsu"],
        "cc_id": "de-anza",
    }
    payload.update(overrides)
    return payload


@pytest.mark.asyncio
async def test_get_plan_without_setup_returns_options(client: AsyncClient) -> None:
    response = await client.get("/api/plan")
    assert response.status_code == 200
    body = response.json()
    assert body["has_plan"] is False
    assert body["summary"] is None
    assert "Fall 2027" in body["options"]["entry_terms"]
    school_ids = {item["id"] for item in body["options"]["schools"]}
    assert {"uc-berkeley", "stanford", "sjsu"} <= school_ids
    assert body["options"]["majors"][0]["name"]["zh-Hans"]


@pytest.mark.asyncio
async def test_direct_undergrad_setup_generates_deadline_backed_tasks(client: AsyncClient) -> None:
    response = await client.post("/api/plan/setup", json=undergrad_setup())
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["has_plan"] is True
    assert body["profile_id"]
    assert body["pathway"] == "direct_undergrad"
    titles = {task["title"]["en"] for task in body["tasks"]}
    assert "Draft four UC Personal Insight Questions" in titles
    assert "Draft the Common Application essay" in titles
    assert "Take TOEFL, IELTS, or Duolingo" in titles
    assert "Receive Form I-20" in titles
    due_dates = {task["due_date"] for task in body["tasks"] if task["due_date"]}
    assert "2027-11-30" in due_dates
    assert "2028-01-05" in due_dates
    citations = [task["citation"]["sourceUrl"] for task in body["tasks"] if task["citation"]]
    assert any(url.endswith(".edu/") or ".edu/" in url or "universityofcalifornia.edu" in url for url in citations)
    assert body["summary"]["overall_readiness_pct"] == 0
    assert 3 <= len(body["summary"]["next_up"]) <= 5
    assert body["summary"]["transfer_tracker"] is None
    school_ids = {item["id"] for item in body["summary"]["schools"]}
    assert school_ids == {"uc-berkeley", "stanford", "mit"}
    berkeley = next(item for item in body["summary"]["schools"] if item["id"] == "uc-berkeley")
    assert berkeley["application_deadline"] == "2027-11-30"
    assert berkeley["citation"]["sourceUrl"].startswith("https://")
    timeline_keys = {item["key"] for item in body["summary"]["timeline_groups"]}
    assert {"november", "january", "visa"} <= timeline_keys
    assert body["tasks"][0]["title"]["zh-Hans"]


@pytest.mark.asyncio
async def test_ca_cc_transfer_setup_includes_tag_cal_getc_and_assist(client: AsyncClient) -> None:
    response = await client.post("/api/plan/setup", json=transfer_setup())
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["pathway"] == "ca_cc_transfer"
    assert body["cc_id"] == "de-anza"
    titles = {task["title"]["en"] for task in body["tasks"]}
    assert "File UC TAG by September 30" in titles
    assert "Finish Cal-GETC general education" in titles
    assert "Submit TAG for UC Davis" in titles
    assert "Submit the UC application for UC Berkeley" in titles
    assert "Submit Cal State Apply for San José State University" in titles
    citations = [task["citation"]["sourceUrl"] for task in body["tasks"] if task["citation"]]
    assert any("assist.org" in url for url in citations)
    assert any("transfer-admission-guarantee" in url or "universityofcalifornia.edu" in url for url in citations)
    due_dates = {task["due_date"] for task in body["tasks"] if task["due_date"]}
    assert "2027-09-30" in due_dates
    assert "2027-11-30" in due_dates
    tracker = body["summary"]["transfer_tracker"]
    assert tracker is not None
    assert tracker["href"] == "/transfer"
    assert tracker["present"] is False
    davis = next(item for item in body["summary"]["schools"] if item["id"] == "uc-davis")
    assert davis["tag_participates"] is True
    assert davis["pathway_badge"]["en"] == "UC TAG campus"


@pytest.mark.asyncio
async def test_transfer_plan_links_live_transfer_tracker_summary(client: AsyncClient) -> None:
    setup = await client.post("/api/plan/setup", json=transfer_setup())
    assert setup.status_code == 201, setup.text
    profile_id = setup.json()["profile_id"]
    saved = await client.put(
        "/api/transfer-tracker/progress",
        json={
            "profile_id": profile_id,
            "cc_id": "de-anza",
            "major_slug": "computer-science",
            "target_school_ids": ["uc-davis", "uc-berkeley"],
            "current_gpa": 3.5,
            "completed_transferable_units": 48,
            "course_statuses": {},
            "cal_getc_statuses": {"1A": {"status": "completed"}},
        },
    )
    assert saved.status_code == 200, saved.text
    loaded = await client.get("/api/plan", params={"profile_id": profile_id})
    assert loaded.status_code == 200
    tracker = loaded.json()["summary"]["transfer_tracker"]
    assert tracker["present"] is True
    assert tracker["cc_id"] == "de-anza"
    assert tracker["transferable_units_completed"] == 48
    assert tracker["href"] == "/transfer"


@pytest.mark.asyncio
async def test_one_tap_status_cycle_persists(client: AsyncClient) -> None:
    setup = await client.post("/api/plan/setup", json=undergrad_setup())
    assert setup.status_code == 201, setup.text
    profile_id = setup.json()["profile_id"]
    task_id = setup.json()["tasks"][0]["id"]
    updated = await client.patch(
        f"/api/plan/tasks/{task_id}",
        json={"profile_id": profile_id, "status": "in_progress"},
    )
    assert updated.status_code == 200, updated.text
    task = next(item for item in updated.json()["tasks"] if item["id"] == task_id)
    assert task["status"] == "in_progress"
    done = await client.patch(
        f"/api/plan/tasks/{task_id}",
        json={"profile_id": profile_id, "status": "done", "notes": "Score sent"},
    )
    assert done.status_code == 200, done.text
    persisted = next(item for item in done.json()["tasks"] if item["id"] == task_id)
    assert persisted["status"] == "done"
    assert persisted["notes"] == "Score sent"
    assert done.json()["summary"]["completed_count"] == 1
    loaded = await client.get("/api/plan", params={"profile_id": profile_id})
    again = next(item for item in loaded.json()["tasks"] if item["id"] == task_id)
    assert again["status"] == "done"


@pytest.mark.asyncio
async def test_custom_task_create_and_delete(client: AsyncClient) -> None:
    setup = await client.post("/api/plan/setup", json=undergrad_setup())
    profile_id = setup.json()["profile_id"]
    created = await client.post(
        "/api/plan/tasks",
        json={
            "profile_id": profile_id,
            "title": "Email the Stanford interviewer",
            "school_id": "stanford",
            "due_date": "2027-12-01",
            "notes": "Ask about housing",
        },
    )
    assert created.status_code == 201, created.text
    custom = next(item for item in created.json()["tasks"] if item["is_custom"])
    assert custom["title"]["en"] == "Email the Stanford interviewer"
    assert custom["school_id"] == "stanford"
    deleted = await client.delete(
        f"/api/plan/tasks/{custom['id']}",
        params={"profile_id": profile_id},
    )
    assert deleted.status_code == 200, deleted.text
    remaining_ids = {item["id"] for item in deleted.json()["tasks"]}
    assert custom["id"] not in remaining_ids


@pytest.mark.asyncio
async def test_anonymous_plan_survives_register_and_login(client: AsyncClient) -> None:
    setup = await client.post("/api/plan/setup", json=undergrad_setup())
    assert setup.status_code == 201, setup.text
    profile_id = setup.json()["profile_id"]
    task_id = setup.json()["tasks"][0]["id"]
    await client.patch(
        f"/api/plan/tasks/{task_id}",
        json={"profile_id": profile_id, "status": "done"},
    )

    session = await register(client, claim_profile_id=profile_id)
    headers = auth_header(session["access_token"])
    loaded = await client.get("/api/plan", headers=headers)
    assert loaded.status_code == 200, loaded.text
    assert loaded.json()["profile_id"] == profile_id
    assert loaded.json()["has_plan"] is True
    claimed = next(item for item in loaded.json()["tasks"] if item["id"] == task_id)
    assert claimed["status"] == "done"

    login = await client.post(
        "/api/auth/login",
        json={"email": REGISTER_PAYLOAD["email"], "password": REGISTER_PAYLOAD["password"]},
    )
    assert login.status_code == 200, login.text
    again = await client.get("/api/plan", headers=auth_header(login.json()["access_token"]))
    assert again.status_code == 200
    assert again.json()["profile_id"] == profile_id
    assert again.json()["has_plan"] is True


@pytest.mark.asyncio
async def test_setup_rejects_invalid_school_count_and_unknown_pathway(client: AsyncClient) -> None:
    too_many = await client.post(
        "/api/plan/setup",
        json=undergrad_setup(
            target_school_ids=["uc-berkeley", "ucla", "ucsd", "stanford", "mit", "nyu"],
        ),
    )
    assert too_many.status_code == 422
    empty = await client.post("/api/plan/setup", json=undergrad_setup(target_school_ids=[]))
    assert empty.status_code == 422
    unknown = await client.post("/api/plan/setup", json=undergrad_setup(pathway="gap_year"))
    assert unknown.status_code == 422
    missing_cc = await client.post(
        "/api/plan/setup",
        json=transfer_setup(cc_id=None),
    )
    assert missing_cc.status_code == 400


@pytest.mark.asyncio
async def test_non_finite_estimated_hours_return_422(client: AsyncClient) -> None:
    setup = await client.post("/api/plan/setup", json=undergrad_setup())
    profile_id = setup.json()["profile_id"]
    nan_response = await client.post(
        "/api/plan/tasks",
        json={"profile_id": profile_id, "title": "Bad hours", "estimated_hours": "NaN"},
    )
    inf_response = await client.post(
        "/api/plan/tasks",
        json={"profile_id": profile_id, "title": "Infinite hours", "estimated_hours": "Infinity"},
    )
    patch_nan = await client.patch(
        f"/api/plan/tasks/{setup.json()['tasks'][0]['id']}",
        json={"profile_id": profile_id, "estimated_hours": "NaN"},
    )
    assert nan_response.status_code == 422
    assert inf_response.status_code == 422
    assert patch_nan.status_code == 422


@pytest.mark.asyncio
async def test_edit_setup_regenerates_generated_tasks_and_keeps_custom(client: AsyncClient) -> None:
    setup = await client.post("/api/plan/setup", json=undergrad_setup())
    profile_id = setup.json()["profile_id"]
    created = await client.post(
        "/api/plan/tasks",
        json={"profile_id": profile_id, "title": "Book a campus visit"},
    )
    custom_id = next(item["id"] for item in created.json()["tasks"] if item["is_custom"])
    updated = await client.post(
        "/api/plan/setup",
        json=undergrad_setup(
            profile_id=profile_id,
            target_school_ids=["ucla", "nyu"],
            entry_term="Fall 2027",
        ),
    )
    assert updated.status_code == 201, updated.text
    body = updated.json()
    assert body["entry_term"] == "Fall 2027"
    assert set(body["target_school_ids"]) == {"ucla", "nyu"}
    assert any(item["id"] == custom_id for item in body["tasks"])
    due_dates = {task["due_date"] for task in body["tasks"] if task["due_date"]}
    assert "2026-11-30" in due_dates


@pytest.mark.asyncio
async def test_running_setup_again_keeps_the_students_work(client: AsyncClient) -> None:
    setup = {
        "pathway": "direct_undergrad",
        "entry_term": "Fall 2027",
        "major_slug": "computer-science",
        "target_school_ids": ["uc-berkeley", "stanford"],
    }
    first = (await client.post("/api/plan/setup", json=setup)).json()
    profile_id = first["profile_id"]
    done, moved, untouched = first["tasks"][:3]
    for task_id, changes in (
        (done["id"], {"status": "done", "notes": "Sent on Monday"}),
        (moved["id"], {"due_date": "2027-02-03", "title": "My own title"}),
    ):
        edit = await client.patch(f"/api/plan/tasks/{task_id}", json={"profile_id": profile_id, **changes})
        assert edit.status_code == 200, edit.text

    setup.update(profile_id=profile_id, entry_term="Fall 2028")
    setup["target_school_ids"] = ["uc-berkeley", "stanford", "mit"]
    second = await client.post("/api/plan/setup", json=setup)
    assert second.status_code == 201, second.text
    tasks = {task["id"]: task for task in second.json()["tasks"]}
    assert len(tasks) > len(first["tasks"])
    assert any(task["school_id"] == "mit" for task in tasks.values())
    assert (tasks[done["id"]]["status"], tasks[done["id"]]["notes"]) == ("done", "Sent on Monday")
    assert tasks[moved["id"]]["due_date"] == "2027-02-03"
    assert tasks[moved["id"]]["title"]["en"] == "My own title"
    assert tasks[untouched["id"]]["due_date"][:4] == str(int(untouched["due_date"][:4]) + 1)
