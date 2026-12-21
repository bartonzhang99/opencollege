from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from kb_pipeline.connectors.base import Claim

TIER_RANK = {
    "human_override": 0,
    "official_cds": 1,
    "ipeds_scorecard": 2,
    "assist_org": 3,
    "web_scraper": 4,
}


class ResolverEngine:
    def resolve(self, claims: list[Claim]) -> dict[str, dict[str, Any]]:
        winners: dict[tuple[str, str, str], Claim] = {}
        observed = datetime.now(UTC)
        for claim in claims:
            if claim.quarantined:
                continue
            key = (claim.institution_slug, claim.domain, claim.field_key)
            current = winners.get(key)
            if current is None or self._beats(claim, current, observed):
                winners[key] = claim
        resolved: dict[str, dict[str, Any]] = {}
        for (slug, domain, field_key), claim in winners.items():
            resolved.setdefault(slug, {})[f"{domain}.{field_key}"] = claim.value
        return resolved

    def _beats(self, candidate: Claim, current: Claim, _observed: datetime) -> bool:
        candidate_rank = TIER_RANK.get(candidate.source_tier, 99)
        current_rank = TIER_RANK.get(current.source_tier, 99)
        if candidate_rank != current_rank:
            return candidate_rank < current_rank
        if candidate.confidence != current.confidence:
            return candidate.confidence > current.confidence
        return True
