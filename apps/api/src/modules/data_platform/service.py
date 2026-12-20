from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from src.data.loader import load_community_colleges, load_universities
from src.data.root import resolve_data_root
from src.models.ids import new_uuid
from src.modules.data_platform.dtos.platform import (
    DataReleaseDto,
    InstitutionClaimDto,
    InstitutionProvenanceDto,
    SourceSnapshotDto,
)
from src.modules.data_platform.errors import DataPlatformError
from src.modules.data_platform.mappers.platform import dump_json, to_provenance_dto
from src.modules.data_platform.repository import DataPlatformRepository

PARSER_VERSION = "overrides-1"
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

    async def seed_gold_release_from_overrides(self) -> DataReleaseDto | None:
        existing = await self._repository.find_published_release()
        if existing is not None:
            return existing
        await self._ingest_yaml_overrides()
        return await self._publish_gold_release("seed-overrides")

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
                    source_url=f"file://{relative}",
                    content_sha256=digest,
                    http_status=200,
                    parser_version=PARSER_VERSION,
                    fetched_at=_now(),
                    raw_payload=json.dumps({"path": relative, "text": raw}, ensure_ascii=False),
                )
            )
        source_url = str(record.get("officialUrl") or record.get("assistUrl") or f"file://{relative}")
        claims = self._claims_for_file(slug, record, path, snapshot.id, source_url)
        existing_keys = {
            (claim.snapshot_id, claim.field_key, claim.domain)
            for claim in await self._repository.list_claims_by_slug(slug)
        }
        for claim in claims:
            key = (claim.snapshot_id, claim.field_key, claim.domain)
            if key in existing_keys:
                continue
            await self._repository.insert_claim(claim)

    def _claims_for_file(
        self,
        slug: str,
        record: dict[str, Any],
        path: Path,
        snapshot_id: str,
        source_url: str,
    ) -> list[InstitutionClaimDto]:
        now = _now()
        ipeds = record.get("ipeds_unitid")
        claims: list[InstitutionClaimDto] = []

        def add(domain: str, field_key: str, value: Any, cycle_year: str | None = None) -> None:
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
                    source_url=source_url,
                    confidence=1.0,
                    observed_at=now,
                    verified_by="yaml_overrides",
                    quarantined=False,
                    quarantine_reason=None,
                )
            )

        name = path.name
        if name == "profile.yaml":
            add("profile", "name", record.get("name"))
            add("profile", "city", record.get("city"))
            add("profile", "state", record.get("state"))
            add("profile", "ipeds_unitid", ipeds)
        elif name.endswith(".yaml") and path.parent.name == "admissions":
            admissions = record.get("admissions") or {}
            add("admissions", "deadlines", admissions.get("deadlines") or record.get("deadlines"), "Fall 2028")
            add("admissions", "tuition_usd", admissions.get("tuition_usd"), "Fall 2028")
            add("admissions", "acceptance_rate", admissions.get("acceptance_rate"), "Fall 2028")
            add("admissions", "essay_prompts", admissions.get("essay_prompts") or [], "Fall 2028")
        elif name == "articulation.yaml":
            transfer = record.get("transfer") or {}
            add("transfer", "tag_participates", record.get("tagParticipates") or transfer.get("tag_participates"))
            add("transfer", "articulation", record.get("articulation") or transfer.get("articulation") or {})
        return claims

    async def _publish_gold_release(self, version_tag: str) -> DataReleaseDto:
        claims = [claim for claim in await self._repository.list_claims() if not claim.quarantined]
        resolved = self._resolve_claims(claims)
        release = await self._repository.insert_release(
            release_id=new_uuid(),
            version_tag=version_tag,
            status="building",
            institution_count=0,
            claim_count=len(claims),
            quarantined_count=0,
            quality_report_json="{}",
        )
        universities = load_universities()
        colleges = load_community_colleges()
        institutions = {**universities, **colleges}
        for slug, record in institutions.items():
            fields = resolved.get(slug, {})
            await self._repository.insert_canonical_institution(
                row_id=new_uuid(),
                release_id=release.release_id,
                slug=slug,
                ipeds_unitid=record.get("ipeds_unitid"),
                payload_json=dump_json(
                    {
                        "slug": slug,
                        "name": fields.get("profile.name", record.get("name")),
                        "city": fields.get("profile.city", record.get("city")),
                        "state": fields.get("profile.state", record.get("state")),
                        "ipeds_unitid": record.get("ipeds_unitid"),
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
            quality_report_json=dump_json({"status": "pass", "source": "yaml_overrides"}),
            published_at=_now(),
        )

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
        candidate_rank = TIER_RANK.get(candidate.source_tier, 99)
        current_rank = TIER_RANK.get(current.source_tier, 99)
        if candidate_rank != current_rank:
            return candidate_rank < current_rank
        if candidate.confidence != current.confidence:
            return candidate.confidence > current.confidence
        return candidate.observed_at >= current.observed_at
