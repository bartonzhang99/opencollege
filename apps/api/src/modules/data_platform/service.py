from __future__ import annotations

import hashlib
import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from src.data.loader import load_community_colleges, load_universities, override_content_hash
from src.data.root import resolve_data_root
from src.models.ids import new_uuid, utcnow
from src.modules.data_platform.dtos.platform import (
    DataReleaseDto,
    InstitutionClaimDto,
    InstitutionProvenanceDto,
    SourceSnapshotDto,
)
from src.modules.data_platform.errors import DataPlatformError, DataQualityError
from src.modules.data_platform.mappers.platform import dump_json, to_provenance_dto
from src.modules.data_platform.repository import DataPlatformRepository

PARSER_VERSION = "overrides-2"
TIER_RANK = {
    "human_override": 0,
    "official_cds": 1,
    "ipeds_scorecard": 2,
    "assist_org": 3,
    "web_scraper": 4,
}


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def _is_stale(verified_at: str | None, stale_after_days: int | None) -> bool:
    if not verified_at or not stale_after_days:
        return False
    try:
        verified = date.fromisoformat(verified_at)
    except ValueError:
        return True
    return (date.today() - verified).days > stale_after_days


class DataPlatformService:
    def __init__(self, repository: DataPlatformRepository) -> None:
        self._repository = repository

    async def get_latest_published_release(self) -> DataReleaseDto:
        release = await self._repository.find_published_release()
        if release is None:
            raise DataPlatformError("No published data release is available", 404)
        return release

    async def get_institution_provenance(self, slug: str) -> InstitutionProvenanceDto:
        claims = await self._repository.list_claims_by_slug(slug)
        if not claims:
            raise DataPlatformError("Institution provenance not found", 404)
        release = await self._repository.find_published_release()
        ipeds = next((claim.ipeds_unitid for claim in claims if claim.ipeds_unitid is not None), None)
        return to_provenance_dto(slug=slug, ipeds_unitid=ipeds, release=release, claims=claims)

    async def serving_snapshot(self) -> dict[str, Any]:
        release = await self.get_latest_published_release()
        rows = await self._repository.list_canonical_institutions(release.release_id)
        explore: list[dict[str, Any]] = []
        plan_schools: list[dict[str, Any]] = []
        plan_colleges: list[dict[str, Any]] = []
        transfer_colleges: list[dict[str, Any]] = []
        transfer_campuses: list[dict[str, Any]] = []
        tag_rules: dict[str, Any] = {}
        articulation: dict[str, Any] = {}
        by_slug = {row.slug: json.loads(row.payload_json) for row in rows}
        from src.data.loader import load_order

        order = load_order()
        for slug in order.get("exploreUniversities", []) + order.get("exploreColleges", []):
            payload = by_slug.get(slug) or {}
            if payload.get("explore"):
                explore.append(payload["explore"])
        for slug in order.get("planSchools", []):
            payload = by_slug.get(slug) or {}
            if payload.get("applicationPlan"):
                plan_schools.append(payload["applicationPlan"])
        for slug in order.get("planColleges", []):
            payload = by_slug.get(slug) or {}
            if payload.get("applicationPlan"):
                plan_colleges.append(payload["applicationPlan"])
        for slug in order.get("transferColleges", []):
            payload = by_slug.get(slug) or {}
            if payload.get("transferTracker"):
                transfer_colleges.append(payload["transferTracker"])
        for slug in order.get("transferCampuses", []):
            payload = by_slug.get(slug) or {}
            campus = (payload.get("transferTracker") or {}).get("campus") if isinstance(payload.get("transferTracker"), dict) else None
            if campus:
                transfer_campuses.append(campus)
            rule = (payload.get("transferTracker") or {}).get("tagRule") if isinstance(payload.get("transferTracker"), dict) else None
            if rule:
                tag_rules[slug] = rule
        for slug, payload in by_slug.items():
            for major, requirements in (payload.get("articulation") or {}).items():
                articulation[f"{slug}::{major}"] = requirements
        return {
            "explore": explore,
            "plan_schools": plan_schools,
            "plan_colleges": plan_colleges,
            "transfer_colleges": transfer_colleges,
            "transfer_campuses": transfer_campuses,
            "tag_rules": tag_rules,
            "articulation": articulation,
        }

    async def sync_gold_release_from_overrides(self) -> DataReleaseDto:
        content_hash = override_content_hash()
        existing = await self._repository.find_published_release_by_hash(content_hash)
        if existing is not None:
            current = await self._repository.find_published_release()
            if current is None or current.release_id == existing.release_id:
                return existing
            # The overrides were reverted to an earlier state: make that release current again.
            return await self._repository.update_published_at(existing.release_id, utcnow())
        await self._ingest_yaml_overrides()
        return await self._publish_gold_release(f"overrides-{content_hash[:12]}", content_hash)

    async def record_blocked_release(self, error: DataQualityError) -> None:
        version_tag = f"{error.version_tag}-blocked"
        if await self._repository.exists_release_by_version_tag(version_tag):
            return
        await self._repository.insert_release(
            release_id=new_uuid(),
            version_tag=version_tag,
            status="failed",
            institution_count=0,
            claim_count=error.claim_count,
            quarantined_count=0,
            quality_report_json=dump_json({"status": "fail", "flagged": error.flags}),
            content_hash=error.content_hash,
        )

    async def _ingest_yaml_overrides(self) -> None:
        root = resolve_data_root() / "overrides"
        records = {**load_universities(), **load_community_colleges()}
        for slug, record in records.items():
            directory = (
                root / "universities" / slug
                if (root / "universities" / slug).is_dir()
                else root / "community-colleges" / slug
            )
            for path in sorted(directory.rglob("*")):
                if path.is_file():
                    await self._ingest_override_file(slug, record, path)

    async def _ingest_override_file(self, slug: str, record: dict[str, Any], path: Path) -> None:
        raw = path.read_text(encoding="utf-8")
        digest = _sha256_text(raw)
        relative = str(path.relative_to(resolve_data_root()))
        snapshot = await self._repository.find_snapshot("yaml_overrides", relative, digest)
        if snapshot is None:
            snapshot = await self._repository.insert_snapshot(
                SourceSnapshotDto(
                    id=new_uuid(),
                    connector_id="yaml_overrides",
                    external_id=relative,
                    source_url=relative,
                    content_sha256=digest,
                    http_status=200,
                    parser_version=PARSER_VERSION,
                    fetched_at=_now(),
                    raw_payload=json.dumps({"path": relative, "text": raw}, ensure_ascii=False),
                )
            )
        claims = self._claims_for_file(slug, record, path, snapshot.id, relative)
        for claim in claims:
            await self._repository.insert_claim(claim)

    def _claims_for_file(
        self,
        slug: str,
        record: dict[str, Any],
        path: Path,
        snapshot_id: str,
        override_path: str,
    ) -> list[InstitutionClaimDto]:
        now = _now()
        ipeds = record.get("ipeds_unitid")
        verified_at = str(record.get("verified_at") or "")
        stale_after = record.get("stale_after_days")
        stale = _is_stale(verified_at or None, int(stale_after) if stale_after else None)
        claims: list[InstitutionClaimDto] = []

        def add(
            domain: str,
            field_key: str,
            value: Any,
            cycle_year: str | None = None,
            cited_url: str | None = None,
        ) -> None:
            claims.append(
                InstitutionClaimDto(
                    id=new_uuid(),
                    snapshot_id=snapshot_id,
                    institution_slug=slug,
                    ipeds_unitid=int(ipeds) if ipeds is not None else None,
                    cycle_year=cycle_year,
                    domain=domain,
                    field_key=field_key,
                    value_json=dump_json(value),
                    source_tier="human_override",
                    source_url=cited_url or override_path,
                    confidence=0.7 if stale else 1.0,
                    observed_at=now,
                    verified_by=override_path,
                    verified_at=verified_at or None,
                    quarantined=stale,
                    quarantine_reason="human override is stale" if stale else None,
                )
            )

        name = path.name
        cited = None
        sources = record.get("sources") or {}
        kb_sources = sources.get("kbSources") if isinstance(sources, dict) else None
        if isinstance(kb_sources, list) and kb_sources:
            cited = str(kb_sources[0].get("url") or "") or None
        if name == "profile.yaml":
            add("profile", "name", record.get("name"), cited_url=override_path)
            add("profile", "city", record.get("city"), cited_url=override_path)
            add("profile", "state", record.get("state"), cited_url=override_path)
            add("profile", "ipeds_unitid", ipeds, cited_url=override_path)
        elif name.endswith(".yaml") and path.parent.name == "admissions":
            admissions = record.get("admissions") or {}
            deadline_cite = None
            deadlines = admissions.get("deadlines") or []
            if deadlines:
                deadline_cite = str((deadlines[0].get("citation") or {}).get("sourceUrl") or deadlines[0].get("source") or "") or None
            add("admissions", "deadlines", deadlines, "Fall 2028", deadline_cite or override_path)
            add("admissions", "tuition_usd", admissions.get("tuition_usd"), "Fall 2028", override_path)
            add("admissions", "acceptance_rate", admissions.get("acceptance_rate"), "Fall 2028", override_path)
            add("admissions", "essay_prompts", admissions.get("essay_prompts") or [], "Fall 2028", override_path)
        elif name == "articulation.yaml":
            transfer = record.get("transfer") or {}
            add("transfer", "tag_participates", record.get("tagParticipates") or transfer.get("tag_participates"), cited_url=override_path)
            add("transfer", "articulation", record.get("articulation") or transfer.get("articulation") or {}, cited_url="https://assist.org/")
        return claims

    async def _publish_gold_release(self, version_tag: str, content_hash: str) -> DataReleaseDto:
        claims = [claim for claim in await self._repository.list_all_claims_for_resolve() if not claim.quarantined]
        resolved = self._resolve_claims(claims)
        previous = await self._repository.find_published_release()
        flags = self._quality_flags(claims, resolved, previous)
        if flags:
            raise DataQualityError(
                version_tag=version_tag,
                content_hash=content_hash,
                claim_count=len(claims),
                flags=flags,
            )
        release = await self._repository.insert_release(
            release_id=new_uuid(),
            version_tag=version_tag,
            status="building",
            institution_count=0,
            claim_count=len(claims),
            quarantined_count=0,
            quality_report_json="{}",
            content_hash=content_hash,
        )
        universities = load_universities()
        colleges = load_community_colleges()
        institutions = {**universities, **colleges}
        for slug, record in institutions.items():
            kind = "community_college" if slug in colleges else "university"
            await self._repository.insert_canonical_institution(
                row_id=new_uuid(),
                release_id=release.release_id,
                slug=slug,
                ipeds_unitid=record.get("ipeds_unitid"),
                payload_json=dump_json(
                    {
                        "slug": slug,
                        "kind": kind,
                        "name": record.get("name"),
                        "city": record.get("city"),
                        "state": record.get("state"),
                        "ipeds_unitid": record.get("ipeds_unitid"),
                        "explore": record.get("explore"),
                        "applicationPlan": record.get("applicationPlan"),
                        "transferTracker": record.get("transferTracker"),
                        "articulation": record.get("articulation") or {},
                        "resolved": resolved.get(slug, {}),
                    }
                ),
            )
            admissions = record.get("admissions") or {}
            cycle = str(admissions.get("cycle") or "2026-27")
            if slug in universities:
                await self._repository.insert_canonical_cycle(
                    row_id=new_uuid(),
                    release_id=release.release_id,
                    institution_slug=slug,
                    cycle=cycle,
                    payload_json=dump_json(admissions),
                )
                for deadline in admissions.get("deadlines") or record.get("deadlines") or []:
                    citation = deadline.get("citation") or {}
                    await self._repository.insert_canonical_deadline(
                        row_id=new_uuid(),
                        release_id=release.release_id,
                        institution_slug=slug,
                        cycle=cycle,
                        plan=str(deadline.get("plan")),
                        deadline_date=str(deadline.get("date")),
                        source_url=str(deadline.get("source") or citation.get("sourceUrl") or ""),
                        payload_json=dump_json(deadline),
                    )
                for prompt in admissions.get("essay_prompts") or []:
                    await self._repository.insert_canonical_essay(
                        row_id=new_uuid(),
                        release_id=release.release_id,
                        institution_slug=slug,
                        cycle=cycle,
                        payload_json=dump_json(prompt),
                    )
            transfer_payload = record.get("transfer") or {
                "tag_participates": record.get("tagParticipates"),
                "articulation": record.get("articulation") or {},
            }
            await self._repository.insert_canonical_transfer(
                row_id=new_uuid(),
                release_id=release.release_id,
                institution_slug=slug,
                payload_json=dump_json(transfer_payload),
            )
        return await self._repository.publish_release(
            release.release_id,
            institution_count=len(institutions),
            quality_report_json=dump_json({"status": "pass", "source": "yaml_overrides", "content_hash": content_hash}),
            published_at=utcnow(),
        )

    def _quality_flags(
        self,
        claims: list[InstitutionClaimDto],
        resolved: dict[str, dict[str, Any]],
        previous: DataReleaseDto | None,
    ) -> list[str]:
        flags: list[str] = []
        slugs = [claim.institution_slug for claim in claims]
        if len(set(slugs)) == 0:
            flags.append("no claims to publish")
        if previous and previous.institution_count and len(resolved) < previous.institution_count * 0.95:
            flags.append("institution count dropped by more than 5%")
        for claim in claims:
            if claim.field_key in {"name", "city", "state"} and json.loads(claim.value_json) in (None, "", {}):
                flags.append(f"{claim.institution_slug}.{claim.field_key} is null")
        return flags

    def _resolve_claims(self, claims: list[InstitutionClaimDto]) -> dict[str, dict[str, Any]]:
        winners: dict[tuple[str, str, str], InstitutionClaimDto] = {}
        for claim in claims:
            key = (claim.institution_slug, claim.domain, claim.field_key)
            current = winners.get(key)
            if current is None or self._beats(claim, current):
                winners[key] = claim
        resolved: dict[str, dict[str, Any]] = {}
        for (slug, domain, field_key), claim in winners.items():
            resolved.setdefault(slug, {})[f"{domain}.{field_key}"] = json.loads(claim.value_json)
        return resolved

    def _beats(self, candidate: InstitutionClaimDto, current: InstitutionClaimDto) -> bool:
        candidate_stale = candidate.quarantined or candidate.confidence < 1.0 and candidate.source_tier == "human_override"
        current_stale = current.quarantined or current.confidence < 1.0 and current.source_tier == "human_override"
        if candidate_stale != current_stale:
            return not candidate_stale
        candidate_rank = TIER_RANK.get(candidate.source_tier, 99)
        current_rank = TIER_RANK.get(current.source_tier, 99)
        if candidate_rank != current_rank:
            return candidate_rank < current_rank
        if candidate.confidence != current.confidence:
            return candidate.confidence > current.confidence
        return candidate.observed_at >= current.observed_at
