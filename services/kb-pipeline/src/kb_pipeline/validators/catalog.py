"""Validate YAML overrides, citation URLs, cycles, and cross-references."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from pydantic import ValidationError
from referencing import Registry, Resource

from kb_pipeline.paths import resolve_data_root
from kb_pipeline.validators.citations import agreement_citation_error, citation_url_error, is_assist_citation
from kb_pipeline.validators.models import (
    AdmissionsCycleOverride,
    ProfileOverride,
    SourcesOverride,
    TransferArticulationOverride,
)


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


def _normalize(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _normalize(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_normalize(item) for item in value]
    if isinstance(value, date):
        return value.isoformat()
    return value


def _load_yaml(path: Path) -> Any:
    return _normalize(yaml.safe_load(path.read_text(encoding="utf-8")))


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
        for key in ("sourceUrl", "url", "source", "assist_url"):
            value = node.get(key)
            if isinstance(value, str) and value.startswith("http"):
                urls.append(value)
        official = node.get("official_urls")
        if isinstance(official, dict):
            for value in official.values():
                if isinstance(value, str):
                    urls.append(value)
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
    parsed: list[date] = []
    for value in values:
        try:
            parsed.append(date.fromisoformat(value))
        except ValueError:
            report.failed.append(f"{label}: invalid date {value}")
    if parsed != sorted(parsed) and all("plan" not in label for _ in [0]):
        # Deadline chronology is checked separately per admissions file.
        pass


def _validate_payload(
    report: ValidationReport,
    label: str,
    payload: Any,
    validator: Draft202012Validator,
    model: type[Any] | None,
) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        report.failed.append(f"{label}: expected a mapping")
        return None
    errors = sorted(validator.iter_errors(payload), key=lambda item: list(item.path))
    if errors:
        for error in errors:
            location = ".".join(str(part) for part in error.path) or "<root>"
            report.failed.append(f"{label}: {location}: {error.message}")
        return payload
    if model is not None:
        try:
            model.model_validate(payload)
        except ValidationError as error:
            report.failed.append(f"{label}: {error.errors()[0]['msg']}")
            return payload
    urls: list[str] = []
    dates: list[str] = []
    _walk_citations(payload, urls, dates)
    for url in urls:
        problem = citation_url_error(url)
        if problem:
            report.failed.append(f"{label}: {problem}")
    _check_dates(report, label, dates)
    report.passed.append(label)
    return payload


def _validate_pathways(report: ValidationReport, pathways: Any) -> None:
    label = "explore-pathways.json"
    if not isinstance(pathways, list):
        report.failed.append(f"{label}: expected a list")
        return
    for index, pathway in enumerate(pathways):
        courses = pathway.get("requiredCourses") if isinstance(pathway, dict) else None
        if not isinstance(courses, list) or not all(isinstance(course, dict) for course in courses):
            report.failed.append(f"{label}: entry {index} is not a pathway with a list of requiredCourses")
            continue
        targets = [pathway["universityId"]] if pathway.get("universityId") else []
        cited = [("pathway", pathway.get("citation"))]
        # General education courses cite the Cal-GETC page, which is not an agreement.
        cited += [
            (str(course.get("code")), course.get("citation"))
            for course in courses
            if course.get("citation") is None or is_assist_citation(course["citation"])
        ]
        for name, citation in cited:
            problem = agreement_citation_error(citation, targets)
            if problem:
                report.failed.append(f"{label}: {pathway.get('id')}.{name}: {problem}")


def validate_data_dir(data_root: Path | None = None) -> ValidationReport:
    root = data_root or resolve_data_root()
    report = ValidationReport()
    schema_dir = root / "schemas"
    try:
        registry, schemas = _schema_registry(schema_dir)
    except (OSError, json.JSONDecodeError, SchemaError) as error:
        report.failed.append(f"schemas: {error}")
        return report

    required = [
        "profile.schema.json",
        "admissions_cycle.schema.json",
        "transfer_articulation.schema.json",
        "sources.schema.json",
    ]
    missing = [name for name in required if name not in schemas]
    if missing:
        report.failed.append(f"schemas: missing {', '.join(missing)}")
        return report

    profile_validator = Draft202012Validator(schemas["profile.schema.json"], registry=registry)
    admissions_validator = Draft202012Validator(schemas["admissions_cycle.schema.json"], registry=registry)
    transfer_validator = Draft202012Validator(schemas["transfer_articulation.schema.json"], registry=registry)
    sources_validator = Draft202012Validator(schemas["sources.schema.json"], registry=registry)

    university_slugs: list[str] = []
    college_slugs: list[str] = []
    unitids: list[int] = []
    source_ids: list[str] = []

    universities_root = root / "overrides" / "universities"
    for directory in sorted(path for path in universities_root.iterdir() if path.is_dir()):
        slug = directory.name
        profile = _validate_payload(
            report,
            f"universities/{slug}/profile.yaml",
            _load_yaml(directory / "profile.yaml"),
            profile_validator,
            ProfileOverride,
        )
        if profile:
            if profile.get("slug") != slug:
                report.failed.append(f"universities/{slug}/profile.yaml: slug must match directory")
            university_slugs.append(slug)
            unitids.append(int(profile["ipeds_unitid"]))
        admissions_dir = directory / "admissions"
        admission_files = sorted(admissions_dir.glob("*.yaml")) if admissions_dir.is_dir() else []
        if not admission_files:
            report.failed.append(f"universities/{slug}: missing admissions cycle YAML")
        for admissions_path in admission_files:
            admissions = _validate_payload(
                report,
                f"universities/{slug}/admissions/{admissions_path.name}",
                _load_yaml(admissions_path),
                admissions_validator,
                AdmissionsCycleOverride,
            )
            if admissions:
                cycle = str(admissions.get("cycle") or "")
                if admissions_path.stem != cycle:
                    report.failed.append(
                        f"universities/{slug}/admissions/{admissions_path.name}: filename must match cycle {cycle}"
                    )
                deadline_dates = [str(item.get("date")) for item in admissions.get("deadlines") or []]
                parsed = []
                for value in deadline_dates:
                    try:
                        parsed.append(date.fromisoformat(value))
                    except ValueError:
                        continue
                if parsed != sorted(parsed):
                    report.failed.append(
                        f"universities/{slug}/admissions/{admissions_path.name}: deadlines must be chronological"
                    )
        transfer_path = directory / "transfer" / "articulation.yaml"
        if transfer_path.is_file():
            _validate_payload(
                report,
                f"universities/{slug}/transfer/articulation.yaml",
                _load_yaml(transfer_path),
                transfer_validator,
                TransferArticulationOverride,
            )
        sources_path = directory / "sources.yaml"
        sources = _validate_payload(
            report,
            f"universities/{slug}/sources.yaml",
            _load_yaml(sources_path),
            sources_validator,
            SourcesOverride,
        )
        if sources:
            for source in sources.get("kbSources") or []:
                source_ids.append(str(source.get("id")))
        for note_name in ("notes.en.md", "notes.zh-Hans.md"):
            note_path = directory / note_name
            if not note_path.is_file() or not note_path.read_text(encoding="utf-8").strip():
                report.failed.append(f"universities/{slug}/{note_name}: missing bilingual notes")
            else:
                report.passed.append(f"universities/{slug}/{note_name}")

    colleges_root = root / "overrides" / "community-colleges"
    for directory in sorted(path for path in colleges_root.iterdir() if path.is_dir()):
        slug = directory.name
        profile = _validate_payload(
            report,
            f"community-colleges/{slug}/profile.yaml",
            _load_yaml(directory / "profile.yaml"),
            profile_validator,
            ProfileOverride,
        )
        if profile:
            if profile.get("slug") != slug:
                report.failed.append(f"community-colleges/{slug}/profile.yaml: slug must match directory")
            college_slugs.append(slug)
            unitids.append(int(profile["ipeds_unitid"]))
        transfer_path = directory / "transfer" / "articulation.yaml"
        transfer = _validate_payload(
            report,
            f"community-colleges/{slug}/transfer/articulation.yaml",
            _load_yaml(transfer_path),
            transfer_validator,
            TransferArticulationOverride,
        )
        if transfer:
            articulation = transfer.get("articulation") or {}
            for major, requirements in articulation.items():
                for requirement in requirements:
                    problem = agreement_citation_error(
                        requirement.get("citation") or {}, requirement.get("target_school_ids") or []
                    )
                    if problem:
                        report.failed.append(f"community-colleges/{slug}: {major}.{requirement.get('id')}: {problem}")
                    for target in requirement.get("target_school_ids") or []:
                        if target not in university_slugs:
                            report.failed.append(
                                f"community-colleges/{slug}: articulation target {target} for {major} does not exist"
                            )
        sources_path = directory / "sources.yaml"
        if sources_path.is_file():
            sources = _validate_payload(
                report,
                f"community-colleges/{slug}/sources.yaml",
                _load_yaml(sources_path),
                sources_validator,
                SourcesOverride,
            )
            if sources:
                for source in sources.get("kbSources") or []:
                    source_ids.append(str(source.get("id")))

    _validate_pathways(report, _load_json(root / "shared" / "explore-pathways.json"))

    system_sources = _load_json(root / "shared" / "system-sources.json")
    for source in system_sources:
        source_ids.append(str(source.get("id")))
        problem = citation_url_error(str(source.get("url")))
        if problem:
            report.failed.append(f"system-sources.json: {problem}")

    duplicate_universities = sorted({item for item in university_slugs if university_slugs.count(item) > 1})
    duplicate_colleges = sorted({item for item in college_slugs if college_slugs.count(item) > 1})
    duplicate_unitids = sorted({item for item in unitids if unitids.count(item) > 1})
    duplicate_sources = sorted({item for item in source_ids if source_ids.count(item) > 1})
    if duplicate_universities:
        report.failed.append(f"duplicate university slugs: {', '.join(duplicate_universities)}")
    if duplicate_colleges:
        report.failed.append(f"duplicate community college slugs: {', '.join(duplicate_colleges)}")
    if duplicate_unitids:
        report.failed.append(f"duplicate ipeds_unitid values: {', '.join(str(item) for item in duplicate_unitids)}")
    if duplicate_sources:
        report.failed.append(f"duplicate KB source ids: {', '.join(duplicate_sources)}")
    if set(university_slugs) & set(college_slugs):
        report.failed.append("university and community college slugs must be unique")

    if not university_slugs:
        report.failed.append("no university overrides found")
    if not college_slugs:
        report.failed.append("no community college overrides found")
    if report.ok:
        report.passed.append(
            f"{len(university_slugs)} universities, {len(college_slugs)} community colleges, {len(set(source_ids))} KB sources"
        )
    return report
