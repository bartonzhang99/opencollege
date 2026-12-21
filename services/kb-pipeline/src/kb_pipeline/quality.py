from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from kb_pipeline.connectors.base import Claim


@dataclass
class QualityReport:
    passed: list[str] = field(default_factory=list)
    flagged: list[str] = field(default_factory=list)
    quarantined: list[Claim] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.flagged


class QualityGateRunner:
    def evaluate(
        self,
        claims: list[Claim],
        resolved: dict[str, dict[str, Any]],
        previous: dict[str, dict[str, Any]] | None = None,
    ) -> tuple[list[Claim], QualityReport]:
        report = QualityReport()
        updated: list[Claim] = []
        slugs = [claim.institution_slug for claim in claims if claim.field_key == "name"]
        unitids = [claim.ipeds_unitid for claim in claims if claim.field_key == "ipeds_unitid" and claim.ipeds_unitid]
        if len(unitids) != len(set(unitids)):
            report.flagged.append("duplicate ipeds_unitid values")
        else:
            report.passed.append("ipeds_unitid uniqueness")
        if len(slugs) != len(set(slugs)):
            report.flagged.append("duplicate slugs")
        else:
            report.passed.append("unique slugs")

        previous = previous or {}
        if previous:
            previous_count = len(previous)
            current_count = len(resolved)
            if previous_count and current_count < previous_count * 0.95:
                report.flagged.append("institution count dropped by more than 5%")
            else:
                report.passed.append("institution count stable")

        for claim in claims:
            reason = self._claim_issue(claim, previous)
            if reason:
                quarantined = Claim(
                    institution_slug=claim.institution_slug,
                    ipeds_unitid=claim.ipeds_unitid,
                    cycle_year=claim.cycle_year,
                    domain=claim.domain,
                    field_key=claim.field_key,
                    value=claim.value,
                    source_tier=claim.source_tier,
                    source_url=claim.source_url,
                    confidence=claim.confidence,
                    quarantined=True,
                    quarantine_reason=reason,
                )
                updated.append(quarantined)
                report.quarantined.append(quarantined)
                report.flagged.append(f"{claim.institution_slug}.{claim.field_key}: {reason}")
            else:
                updated.append(claim)
        if not report.quarantined:
            report.passed.append("no quarantined claims")
        return updated, report

    def _claim_issue(self, claim: Claim, previous: dict[str, dict[str, Any]]) -> str | None:
        if claim.field_key == "ipeds_unitid" and claim.value is not None:
            try:
                unitid = int(claim.value)
            except (TypeError, ValueError):
                return "ipeds_unitid is not an integer"
            if unitid < 100000 or unitid > 999999:
                return "ipeds_unitid is outside the 6-digit range"
        if claim.cycle_year and claim.domain == "admissions" and claim.field_key == "deadlines":
            if not isinstance(claim.value, list):
                return "deadlines must be a list"
        if claim.field_key in {"name", "city", "state"} and claim.value in (None, "", {}):
            return "core field is null"
        if (
            claim.field_key == "acceptance_rate"
            and claim.source_tier != "human_override"
            and isinstance(claim.value, (int, float))
        ):
            previous_fields = previous.get(claim.institution_slug) or {}
            previous_rate = previous_fields.get("admissions.acceptance_rate")
            if isinstance(previous_rate, (int, float)) and abs(float(claim.value) - float(previous_rate)) > 0.15:
                return "acceptance rate swung more than 15 percentage points without a human_override"
        return None
