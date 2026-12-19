import re

from kb_pipeline.models import ExtractedFact, FetchResult, SourceRecord

DEADLINE_RE = re.compile(
    r"(November 1|November 30|January 5|January 4|January 3|February 1|October 1)",
    re.IGNORECASE,
)
GPA_RE = re.compile(r"(\d\.\d{1,2})\s*GPA", re.IGNORECASE)
TAG_RE = re.compile(r"Transfer Admission Guarantee|TAG", re.IGNORECASE)


class Extractor:
    def extract(self, source: SourceRecord, fetched: FetchResult) -> list[ExtractedFact]:
        text = _visible_text(fetched.body)
        facts: list[ExtractedFact] = []
        deadline = DEADLINE_RE.search(text)
        if deadline:
            snippet = _snippet(text, deadline.start())
            facts.append(
                ExtractedFact(
                    source_id=source.id,
                    source_url=source.url,
                    cycle_year=source.cycle_year,
                    field="deadline",
                    value=deadline.group(1),
                    snippet=snippet,
                    confidence=0.86,
                )
            )
        gpa = GPA_RE.search(text)
        if gpa:
            facts.append(
                ExtractedFact(
                    source_id=source.id,
                    source_url=source.url,
                    cycle_year=source.cycle_year,
                    field="gpa",
                    value=gpa.group(1),
                    snippet=_snippet(text, gpa.start()),
                    confidence=0.8,
                )
            )
        if TAG_RE.search(text):
            match = TAG_RE.search(text)
            assert match is not None
            facts.append(
                ExtractedFact(
                    source_id=source.id,
                    source_url=source.url,
                    cycle_year=source.cycle_year,
                    field="tag",
                    value="mentioned",
                    snippet=_snippet(text, match.start()),
                    confidence=0.78,
                )
            )
        if not facts and text:
            facts.append(
                ExtractedFact(
                    source_id=source.id,
                    source_url=source.url,
                    cycle_year=source.cycle_year,
                    field="page_summary",
                    value=text[:180],
                    snippet=text[:180] if len(text) >= 8 else "Official source page captured.",
                    confidence=0.55,
                )
            )
        return facts


def _visible_text(html: str) -> str:
    stripped = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.IGNORECASE)
    stripped = re.sub(r"<style[\s\S]*?</style>", " ", stripped, flags=re.IGNORECASE)
    stripped = re.sub(r"<[^>]+>", " ", stripped)
    return " ".join(stripped.split())


def _snippet(text: str, index: int) -> str:
    start = max(0, index - 40)
    end = min(len(text), index + 80)
    snippet = text[start:end].strip()
    return snippet if len(snippet) >= 8 else text[:80]
