"""Validate modular school manifests, citation URLs, and cross-references."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from referencing import Registry, Resource

from kb_pipeline.paths import resolve_data_root
from kb_pipeline.validators.citations import citation_url_error


@dataclass
class ValidationReport:
    passed: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.failed

    def render(self) -> str:
        lines = ["OpenCollege data validation"]
        for item in self.passed:
            lines.append(f"PASS  {item}")
        for item in self.failed:
            lines.append(f"FAIL  {item}")
        lines.append("PASS" if self.ok else "FAIL")
        return "\n".join(lines)


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _schema_registry(schema_dir: Path) -> tuple[Registry, dict[str, Any]]:
    schemas: dict[str, Any] = {}
    registry = Registry()
    for path in sorted(schema_dir.glob("*.json")):
        payload = _load_json(path)
        schemas[path.name] = payload
        resource = Resource.from_contents(payload)
        registry = registry.with_resource(path.name, resource)
        schema_id = payload.get("$id")
        if isinstance(schema_id, str):
            registry = registry.with_resource(schema_id, resource)
    return registry, schemas


def _walk_citations(node: Any, urls: list[str], dates: list[str]) -> None:
    if isinstance(node, dict):
        url = node.get("sourceUrl") or node.get("url") or node.get("officialUrl")
        if isinstance(url, str):
            urls.append(url)
        verified = node.get("lastVerified")
        if isinstance(verified, str):
            dates.append(verified)
        deadline = node.get("date")
        if isinstance(deadline, str) and "plan" in node:
            dates.append(deadline)
        for value in node.values():
            _walk_citations(value, urls, dates)
    elif isinstance(node, list):
        for item in node:
            _walk_citations(item, urls, dates)


def _check_dates(report: ValidationReport, label: str, values: list[str]) -> None:
    for value in values:
        try:
            date.fromisoformat(value)
        except ValueError:
            report.failed.append(f"{label}: invalid date {value}")


def validate_data_dir(data_root: Path | None = None) -> ValidationReport:
    root = data_root or resolve_data_root()
    report = ValidationReport()
    schema_dir = root / "schemas"
    try:
        registry, schemas = _schema_registry(schema_dir)
    except (OSError, json.JSONDecodeError, SchemaError) as error:
        report.failed.append(f"schemas: {error}")
        return report

    university_schema = schemas.get("university.schema.json")
    college_schema = schemas.get("community-college.schema.json")
    if university_schema is None or college_schema is None:
        report.failed.append("schemas: university.schema.json and community-college.schema.json are required")
        return report

    university_validator = Draft202012Validator(university_schema, registry=registry)
    college_validator = Draft202012Validator(college_schema, registry=registry)

    university_ids: list[str] = []
    college_ids: list[str] = []
    source_ids: list[str] = []

    def validate_file(path: Path, validator: Draft202012Validator, expected_id: str) -> dict[str, Any] | None:
        try:
            payload = _load_json(path)
        except (OSError, json.JSONDecodeError) as error:
            report.failed.append(f"{path.name}: {error}")
            return None
        errors = sorted(validator.iter_errors(payload), key=lambda item: list(item.path))
        if errors:
            for error in errors:
                location = ".".join(str(part) for part in error.path) or "<root>"
                report.failed.append(f"{path.name}: {location}: {error.message}")
            return payload if isinstance(payload, dict) else None
        if payload.get("id") != expected_id or payload.get("slug") != expected_id:
            report.failed.append(f"{path.name}: id/slug must match filename {expected_id}")
        urls: list[str] = []
        dates: list[str] = []
        _walk_citations(payload, urls, dates)
        for url in urls:
            problem = citation_url_error(url)
            if problem:
                report.failed.append(f"{path.name}: {problem}")
        _check_dates(report, path.name, dates)
        report.passed.append(path.name)
        return payload

    for path in sorted((root / "universities").glob("*.json")):
        payload = validate_file(path, university_validator, path.stem)
        if payload:
            university_ids.append(str(payload.get("id")))
            for source in payload.get("kbSources") or []:
                source_ids.append(str(source.get("id")))

    for path in sorted((root / "community-colleges").glob("*.json")):
        payload = validate_file(path, college_validator, path.stem)
        if payload:
            college_ids.append(str(payload.get("id")))
            for source in payload.get("kbSources") or []:
                source_ids.append(str(source.get("id")))
            articulation = payload.get("articulation") or {}
            for major, requirements in articulation.items():
                for requirement in requirements:
                    for target in requirement.get("target_school_ids") or []:
                        if target not in university_ids and target not in {
                            item.stem for item in (root / "universities").glob("*.json")
                        }:
                            report.failed.append(
                                f"{path.name}: articulation target {target} for {major} does not exist"
                            )

    system_sources = _load_json(root / "shared" / "system-sources.json")
    for source in system_sources:
        source_ids.append(str(source.get("id")))
        problem = citation_url_error(str(source.get("url")))
        if problem:
            report.failed.append(f"system-sources.json: {problem}")

    duplicate_universities = sorted({item for item in university_ids if university_ids.count(item) > 1})
    duplicate_colleges = sorted({item for item in college_ids if college_ids.count(item) > 1})
    duplicate_sources = sorted({item for item in source_ids if source_ids.count(item) > 1})
    if duplicate_universities:
        report.failed.append(f"duplicate university ids: {', '.join(duplicate_universities)}")
    if duplicate_colleges:
        report.failed.append(f"duplicate community college ids: {', '.join(duplicate_colleges)}")
    if duplicate_sources:
        report.failed.append(f"duplicate KB source ids: {', '.join(duplicate_sources)}")

    if not university_ids:
        report.failed.append("no university manifests found")
    if not college_ids:
        report.failed.append("no community college manifests found")
    if report.ok:
        report.passed.append(
            f"{len(university_ids)} universities, {len(college_ids)} community colleges, {len(set(source_ids))} KB sources"
        )
    return report
