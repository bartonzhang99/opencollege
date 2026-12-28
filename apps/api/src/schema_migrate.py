"""Boot-time and Alembic helpers that normalize legacy plan JSON columns."""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection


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
    if all(isinstance(payload.get(key), str) and payload.get(key) for key in snake):
        return {
            "source_name": str(payload["source_name"]),
            "source_url": str(payload["source_url"]),
            "cycle_year": str(payload["cycle_year"]),
            "last_verified": str(payload["last_verified"]),
            "snippet": str(payload["snippet"]),
        }
    if all(isinstance(payload.get(key), str) and payload.get(key) for key in camel):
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
        existing = connection.execute(
            text("SELECT 1 FROM application_plan_schools WHERE plan_id = :plan_id LIMIT 1"),
            {"plan_id": row["id"]},
        ).first()
        if existing is not None:
            continue
        for index, school_id in enumerate(parse_school_ids(row["target_school_ids_json"])):
            connection.execute(
                text(
                    "INSERT INTO application_plan_schools (id, plan_id, school_id, sort_order) "
                    "VALUES (:id, :plan_id, :school_id, :sort_order)"
                ),
                {
                    "id": str(uuid4()),
                    "plan_id": row["id"],
                    "school_id": school_id,
                    "sort_order": index,
                },
            )


def _backfill_task_citations(connection: Connection, inspector: Any, tables: set[str]) -> None:
    if "application_plan_tasks" not in tables:
        return
    columns = {column["name"] for column in inspector.get_columns("application_plan_tasks")}
    if "citation_json" not in columns:
        return
    rows = connection.execute(
        text(
            "SELECT id, citation_json, citation_source_name FROM application_plan_tasks "
            "WHERE citation_json IS NOT NULL"
        )
    ).mappings()
    for row in rows:
        if row["citation_source_name"]:
            continue
        citation = parse_citation(row["citation_json"])
        if citation is None:
            continue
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
            existing = connection.execute(
                text("SELECT 1 FROM transfer_plan_schools WHERE plan_id = :plan_id LIMIT 1"),
                {"plan_id": plan_id},
            ).first()
            if existing is None:
                for index, school_id in enumerate(parse_school_ids(row.get("target_school_ids_json"))):
                    connection.execute(
                        text(
                            "INSERT INTO transfer_plan_schools (id, plan_id, school_id, sort_order) "
                            "VALUES (:id, :plan_id, :school_id, :sort_order)"
                        ),
                        {
                            "id": str(uuid4()),
                            "plan_id": plan_id,
                            "school_id": school_id,
                            "sort_order": index,
                        },
                    )
        if "course_statuses_json" in columns and "transfer_course_progress" in tables:
            existing = connection.execute(
                text("SELECT 1 FROM transfer_course_progress WHERE plan_id = :plan_id LIMIT 1"),
                {"plan_id": plan_id},
            ).first()
            if existing is None:
                for requirement_id, (status, grade) in parse_status_map(row.get("course_statuses_json")).items():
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
            existing = connection.execute(
                text("SELECT 1 FROM transfer_cal_getc_progress WHERE plan_id = :plan_id LIMIT 1"),
                {"plan_id": plan_id},
            ).first()
            if existing is None:
                for area_id, (status, grade) in parse_status_map(row.get("cal_getc_statuses_json")).items():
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
        ("application_plans", "target_school_ids_json"),
        ("application_plan_tasks", "citation_json"),
        ("transfer_plans", "target_school_ids_json"),
        ("transfer_plans", "course_statuses_json"),
        ("transfer_plans", "cal_getc_statuses_json"),
    )
    for table, column in drops:
        if table not in tables:
            continue
        columns = {item["name"] for item in inspector.get_columns(table)}
        if column in columns:
            connection.execute(text(f"ALTER TABLE {table} DROP COLUMN {column}"))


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
