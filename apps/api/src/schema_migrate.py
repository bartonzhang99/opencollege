"""Boot-time and Alembic helpers that normalize legacy plan JSON columns."""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection

SCHOOL_ID_MAX = 64
REQUIREMENT_ID_MAX = 64
AREA_ID_MAX = 64
GRADE_MAX = 8
CITATION_SOURCE_NAME_MAX = 256
CITATION_CYCLE_YEAR_MAX = 32
CITATION_LAST_VERIFIED_MAX = 32

_CITATION_COLUMNS = (
    "citation_source_name",
    "citation_source_url",
    "citation_cycle_year",
    "citation_last_verified",
    "citation_snippet",
)


class PlanCollectionMigrationError(RuntimeError):
    """Raised when legacy plan JSON cannot be copied into the normalized tables."""


def normalize_legacy_plan_collections(connection: Connection) -> None:
    inspector = inspect(connection)
    inspector.clear_cache()
    tables = set(inspector.get_table_names())
    _ensure_citation_columns(connection, inspector, tables)
    inspector.clear_cache()
    tables = set(inspector.get_table_names())
    _backfill_application_plan_schools(connection, inspector, tables)
    _backfill_task_citations(connection, inspector, tables)
    _backfill_transfer_collections(connection, inspector, tables)
    inspector.clear_cache()
    tables = set(inspector.get_table_names())
    _drop_legacy_json_columns(connection, inspector, tables)


def restore_legacy_plan_collections(connection: Connection) -> None:
    inspector = inspect(connection)
    inspector.clear_cache()
    tables = set(inspector.get_table_names())
    _restore_application_plan_schools(connection, inspector, tables)
    _restore_task_citations(connection, inspector, tables)
    _restore_transfer_collections(connection, inspector, tables)


def parse_school_ids(raw: str | None) -> list[str]:
    payload = _load_json(raw, [])
    if not isinstance(payload, list):
        return []
    school_ids: list[str] = []
    for item in payload:
        if isinstance(item, str) and item and item not in school_ids:
            school_ids.append(item)
    return school_ids


def parse_status_map(raw: str | None) -> dict[str, tuple[str, str | None]]:
    payload = _load_json(raw, {})
    if not isinstance(payload, dict):
        return {}
    parsed: dict[str, tuple[str, str | None]] = {}
    for key, item in payload.items():
        if not isinstance(key, str) or not key:
            continue
        if isinstance(item, str):
            parsed[key] = (_course_status(item), None)
            continue
        if isinstance(item, dict):
            status = _course_status(str(item.get("status", "not_started")))
            grade_value = item.get("grade")
            grade = str(grade_value).strip() if isinstance(grade_value, str) and grade_value.strip() else None
            parsed[key] = (status, grade)
    return parsed


def parse_citation(raw: str | None) -> dict[str, str] | None:
    payload = _load_json(raw, None)
    if not isinstance(payload, dict):
        return None
    snake = ("source_name", "source_url", "cycle_year", "last_verified", "snippet")
    camel = ("sourceName", "sourceUrl", "cycleYear", "lastVerified", "snippet")
    if all(isinstance(payload.get(key), str) for key in snake):
        return {
            "source_name": str(payload["source_name"]),
            "source_url": str(payload["source_url"]),
            "cycle_year": str(payload["cycle_year"]),
            "last_verified": str(payload["last_verified"]),
            "snippet": str(payload["snippet"]),
        }
    if all(isinstance(payload.get(key), str) for key in camel):
        return {
            "source_name": str(payload["sourceName"]),
            "source_url": str(payload["sourceUrl"]),
            "cycle_year": str(payload["cycleYear"]),
            "last_verified": str(payload["lastVerified"]),
            "snippet": str(payload["snippet"]),
        }
    return None


def _ensure_citation_columns(connection: Connection, inspector: Any, tables: set[str]) -> None:
    if "application_plan_tasks" not in tables:
        return
    columns = {column["name"] for column in inspector.get_columns("application_plan_tasks")}
    additions = {
        "citation_source_name": "VARCHAR(256)",
        "citation_source_url": "TEXT",
        "citation_cycle_year": "VARCHAR(32)",
        "citation_last_verified": "VARCHAR(32)",
        "citation_snippet": "TEXT",
    }
    for name, ddl in additions.items():
        if name not in columns:
            connection.execute(text(f"ALTER TABLE application_plan_tasks ADD COLUMN {name} {ddl}"))


def _backfill_application_plan_schools(connection: Connection, inspector: Any, tables: set[str]) -> None:
    if "application_plans" not in tables or "application_plan_schools" not in tables:
        return
    columns = {column["name"] for column in inspector.get_columns("application_plans")}
    if "target_school_ids_json" not in columns:
        return
    rows = connection.execute(text("SELECT id, target_school_ids_json FROM application_plans")).mappings()
    for row in rows:
        existing = {
            item[0]
            for item in connection.execute(
                text("SELECT school_id FROM application_plan_schools WHERE plan_id = :plan_id"),
                {"plan_id": row["id"]},
            )
        }
        next_order = connection.execute(
            text("SELECT COALESCE(MAX(sort_order), -1) FROM application_plan_schools WHERE plan_id = :plan_id"),
            {"plan_id": row["id"]},
        ).scalar_one()
        for school_id in parse_school_ids(row["target_school_ids_json"]):
            _require_length("application plan school_id", school_id, SCHOOL_ID_MAX)
            if school_id in existing:
                continue
            next_order += 1
            connection.execute(
                text(
                    "INSERT INTO application_plan_schools (id, plan_id, school_id, sort_order) "
                    "VALUES (:id, :plan_id, :school_id, :sort_order)"
                ),
                {
                    "id": str(uuid4()),
                    "plan_id": row["id"],
                    "school_id": school_id,
                    "sort_order": next_order,
                },
            )
            existing.add(school_id)


def _backfill_task_citations(connection: Connection, inspector: Any, tables: set[str]) -> None:
    if "application_plan_tasks" not in tables:
        return
    columns = {column["name"] for column in inspector.get_columns("application_plan_tasks")}
    if "citation_json" not in columns or not set(_CITATION_COLUMNS).issubset(columns):
        return
    rows = connection.execute(
        text(
            "SELECT id, citation_json, citation_source_name FROM application_plan_tasks "
            "WHERE citation_json IS NOT NULL"
        )
    ).mappings()
    for row in rows:
        if row["citation_source_name"] is not None:
            continue
        citation = parse_citation(row["citation_json"])
        if citation is None:
            continue
        _require_length("citation source_name", citation["source_name"], CITATION_SOURCE_NAME_MAX)
        _require_length("citation cycle_year", citation["cycle_year"], CITATION_CYCLE_YEAR_MAX)
        _require_length("citation last_verified", citation["last_verified"], CITATION_LAST_VERIFIED_MAX)
        connection.execute(
            text(
                "UPDATE application_plan_tasks SET "
                "citation_source_name = :source_name, "
                "citation_source_url = :source_url, "
                "citation_cycle_year = :cycle_year, "
                "citation_last_verified = :last_verified, "
                "citation_snippet = :snippet "
                "WHERE id = :id"
            ),
            {**citation, "id": row["id"]},
        )


def _backfill_transfer_collections(connection: Connection, inspector: Any, tables: set[str]) -> None:
    if "transfer_plans" not in tables:
        return
    columns = {column["name"] for column in inspector.get_columns("transfer_plans")}
    rows = connection.execute(text("SELECT * FROM transfer_plans")).mappings()
    for row in rows:
        plan_id = row["id"]
        if "target_school_ids_json" in columns and "transfer_plan_schools" in tables:
            existing = {
                item[0]
                for item in connection.execute(
                    text("SELECT school_id FROM transfer_plan_schools WHERE plan_id = :plan_id"),
                    {"plan_id": plan_id},
                )
            }
            next_order = connection.execute(
                text("SELECT COALESCE(MAX(sort_order), -1) FROM transfer_plan_schools WHERE plan_id = :plan_id"),
                {"plan_id": plan_id},
            ).scalar_one()
            for school_id in parse_school_ids(row.get("target_school_ids_json")):
                _require_length("transfer plan school_id", school_id, SCHOOL_ID_MAX)
                if school_id in existing:
                    continue
                next_order += 1
                connection.execute(
                    text(
                        "INSERT INTO transfer_plan_schools (id, plan_id, school_id, sort_order) "
                        "VALUES (:id, :plan_id, :school_id, :sort_order)"
                    ),
                    {
                        "id": str(uuid4()),
                        "plan_id": plan_id,
                        "school_id": school_id,
                        "sort_order": next_order,
                    },
                )
                existing.add(school_id)
        if "course_statuses_json" in columns and "transfer_course_progress" in tables:
            existing = {
                item[0]
                for item in connection.execute(
                    text("SELECT requirement_id FROM transfer_course_progress WHERE plan_id = :plan_id"),
                    {"plan_id": plan_id},
                )
            }
            for requirement_id, (status, grade) in parse_status_map(row.get("course_statuses_json")).items():
                _require_length("course requirement_id", requirement_id, REQUIREMENT_ID_MAX)
                if grade is not None:
                    _require_length("course grade", grade, GRADE_MAX)
                if requirement_id in existing:
                    continue
                connection.execute(
                    text(
                        "INSERT INTO transfer_course_progress "
                        "(id, plan_id, requirement_id, status, grade) "
                        "VALUES (:id, :plan_id, :requirement_id, :status, :grade)"
                    ),
                    {
                        "id": str(uuid4()),
                        "plan_id": plan_id,
                        "requirement_id": requirement_id,
                        "status": status,
                        "grade": grade,
                    },
                )
        if "cal_getc_statuses_json" in columns and "transfer_cal_getc_progress" in tables:
            existing = {
                item[0]
                for item in connection.execute(
                    text("SELECT area_id FROM transfer_cal_getc_progress WHERE plan_id = :plan_id"),
                    {"plan_id": plan_id},
                )
            }
            for area_id, (status, grade) in parse_status_map(row.get("cal_getc_statuses_json")).items():
                _require_length("Cal-GETC area_id", area_id, AREA_ID_MAX)
                if grade is not None:
                    _require_length("Cal-GETC grade", grade, GRADE_MAX)
                if area_id in existing:
                    continue
                connection.execute(
                    text(
                        "INSERT INTO transfer_cal_getc_progress "
                        "(id, plan_id, area_id, status, grade) "
                        "VALUES (:id, :plan_id, :area_id, :status, :grade)"
                    ),
                    {
                        "id": str(uuid4()),
                        "plan_id": plan_id,
                        "area_id": area_id,
                        "status": status,
                        "grade": grade,
                    },
                )


def _drop_legacy_json_columns(connection: Connection, inspector: Any, tables: set[str]) -> None:
    drops = (
        ("application_plans", "target_school_ids_json", "application_plan_schools", ()),
        ("application_plan_tasks", "citation_json", None, _CITATION_COLUMNS),
        ("transfer_plans", "target_school_ids_json", "transfer_plan_schools", ()),
        ("transfer_plans", "course_statuses_json", "transfer_course_progress", ()),
        ("transfer_plans", "cal_getc_statuses_json", "transfer_cal_getc_progress", ()),
    )
    for table, column, required_table, required_columns in drops:
        if table not in tables:
            continue
        if required_table is not None and required_table not in tables:
            continue
        columns = {item["name"] for item in inspector.get_columns(table)}
        if required_columns and not set(required_columns).issubset(columns):
            continue
        if column in columns:
            connection.execute(text(f"ALTER TABLE {table} DROP COLUMN {column}"))
            inspector.clear_cache()


def _restore_application_plan_schools(connection: Connection, inspector: Any, tables: set[str]) -> None:
    if "application_plans" not in tables or "application_plan_schools" not in tables:
        return
    columns = {column["name"] for column in inspector.get_columns("application_plans")}
    if "target_school_ids_json" not in columns:
        return
    plan_ids = [row[0] for row in connection.execute(text("SELECT id FROM application_plans"))]
    for plan_id in plan_ids:
        school_ids = [
            row[0]
            for row in connection.execute(
                text(
                    "SELECT school_id FROM application_plan_schools "
                    "WHERE plan_id = :plan_id ORDER BY sort_order ASC, school_id ASC"
                ),
                {"plan_id": plan_id},
            )
        ]
        connection.execute(
            text("UPDATE application_plans SET target_school_ids_json = :payload WHERE id = :plan_id"),
            {"payload": json.dumps(school_ids), "plan_id": plan_id},
        )


def _restore_task_citations(connection: Connection, inspector: Any, tables: set[str]) -> None:
    if "application_plan_tasks" not in tables:
        return
    columns = {column["name"] for column in inspector.get_columns("application_plan_tasks")}
    if "citation_json" not in columns or not set(_CITATION_COLUMNS).issubset(columns):
        return
    rows = connection.execute(
        text(
            "SELECT id, citation_source_name, citation_source_url, citation_cycle_year, "
            "citation_last_verified, citation_snippet FROM application_plan_tasks"
        )
    ).mappings()
    for row in rows:
        values = [row[column] for column in _CITATION_COLUMNS]
        if any(value is None for value in values):
            continue
        payload = {
            "sourceName": row["citation_source_name"],
            "sourceUrl": row["citation_source_url"],
            "cycleYear": row["citation_cycle_year"],
            "lastVerified": row["citation_last_verified"],
            "snippet": row["citation_snippet"],
        }
        connection.execute(
            text("UPDATE application_plan_tasks SET citation_json = :payload WHERE id = :id"),
            {"payload": json.dumps(payload), "id": row["id"]},
        )


def _restore_transfer_collections(connection: Connection, inspector: Any, tables: set[str]) -> None:
    if "transfer_plans" not in tables:
        return
    columns = {column["name"] for column in inspector.get_columns("transfer_plans")}
    plan_ids = [row[0] for row in connection.execute(text("SELECT id FROM transfer_plans"))]
    for plan_id in plan_ids:
        if "target_school_ids_json" in columns and "transfer_plan_schools" in tables:
            school_ids = [
                row[0]
                for row in connection.execute(
                    text(
                        "SELECT school_id FROM transfer_plan_schools "
                        "WHERE plan_id = :plan_id ORDER BY sort_order ASC, school_id ASC"
                    ),
                    {"plan_id": plan_id},
                )
            ]
            connection.execute(
                text("UPDATE transfer_plans SET target_school_ids_json = :payload WHERE id = :plan_id"),
                {"payload": json.dumps(school_ids), "plan_id": plan_id},
            )
        if "course_statuses_json" in columns and "transfer_course_progress" in tables:
            statuses = {
                row[0]: {"status": row[1], "grade": row[2]}
                for row in connection.execute(
                    text(
                        "SELECT requirement_id, status, grade FROM transfer_course_progress "
                        "WHERE plan_id = :plan_id"
                    ),
                    {"plan_id": plan_id},
                )
            }
            connection.execute(
                text("UPDATE transfer_plans SET course_statuses_json = :payload WHERE id = :plan_id"),
                {"payload": json.dumps(statuses), "plan_id": plan_id},
            )
        if "cal_getc_statuses_json" in columns and "transfer_cal_getc_progress" in tables:
            statuses = {
                row[0]: {"status": row[1], "grade": row[2]}
                for row in connection.execute(
                    text(
                        "SELECT area_id, status, grade FROM transfer_cal_getc_progress "
                        "WHERE plan_id = :plan_id"
                    ),
                    {"plan_id": plan_id},
                )
            }
            connection.execute(
                text("UPDATE transfer_plans SET cal_getc_statuses_json = :payload WHERE id = :plan_id"),
                {"payload": json.dumps(statuses), "plan_id": plan_id},
            )


def _require_length(label: str, value: str, maximum: int) -> None:
    if len(value) > maximum:
        raise PlanCollectionMigrationError(f"{label} exceeds {maximum} characters")


def _load_json(raw: str | None, fallback: Any) -> Any:
    if raw is None or raw == "":
        return fallback
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return fallback


def _course_status(value: str) -> str:
    if value in {"not_started", "in_progress", "completed"}:
        return value
    return "not_started"
