from datetime import date

from kb_pipeline.models import ExtractedFact, VerifiedFact

AUTO_PUBLISH = 0.75


class Verifier:
    def verify(self, fact: ExtractedFact) -> VerifiedFact:
        reasons: list[str] = []
        if not fact.source_url.startswith("https://"):
            reasons.append("source_url_must_be_https")
        if "Fall 20" not in fact.cycle_year and "20" not in fact.cycle_year:
            reasons.append("cycle_year_missing")
        if len(fact.snippet) < 8:
            reasons.append("snippet_too_short")
        if fact.field == "deadline" and not _looks_like_deadline(fact.value):
            reasons.append("deadline_unrecognized")
        if fact.field == "gpa":
            try:
                gpa = float(fact.value)
            except ValueError:
                reasons.append("gpa_not_numeric")
            else:
                if gpa < 0 or gpa > 4.5:
                    reasons.append("gpa_out_of_range")
        if reasons:
            return VerifiedFact(fact=fact, publish_state="rejected", reasons=reasons)
        if fact.confidence < AUTO_PUBLISH:
            return VerifiedFact(fact=fact, publish_state="review", reasons=["below_confidence_threshold"])
        return VerifiedFact(fact=fact, publish_state="published", reasons=[])


def _looks_like_deadline(value: str) -> bool:
    months = ("January", "February", "October", "November")
    return any(month in value for month in months)


def cycle_year_sane(cycle_year: str, today: date | None = None) -> bool:
    current = today or date.today()
    return str(current.year) in cycle_year or str(current.year + 1) in cycle_year
