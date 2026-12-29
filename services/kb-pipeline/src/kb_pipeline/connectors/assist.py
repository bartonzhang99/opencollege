from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from kb_pipeline.connectors.base import Claim, DiscoveredItem, ExtractedRecord, FetchedPayload, SourceUnavailableError
from kb_pipeline.paths import resolve_data_root
from kb_pipeline.safety import ASSIST_ACCESS_NOTE
from kb_pipeline.validators.citations import ASSIST_HOME, is_agreement_url

# Two slugs of this size and the prefix fit the 128 characters of institution_claims.field_key.
SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MAX_SLUG_LENGTH = 50
ACADEMIC_YEAR_RE = re.compile(r"20[0-9]{2}-20[0-9]{2}")
MAX_URL_LENGTH = 1024


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class AssistOrgConnector:
    """Read ASSIST agreement files from a folder. It never downloads anything from assist.org.

    ASSIST prohibits automated access to its data without permission, and its API needs a key
    issued under a license. Add the API client here once OpenCollege holds one.
    """

    connector_id = "assist_org"
    source_tier = "assist_org"

    def __init__(self, *, data_root: Path | None = None, fixture_dir: Path | None = None) -> None:
        self._root = data_root or resolve_data_root()
        self._fixture_dir = fixture_dir

    def discover(self, school: str | None = None) -> list[DiscoveredItem]:
        items: list[DiscoveredItem] = []
        colleges = self._root / "overrides" / "community-colleges"
        for directory in sorted(path for path in colleges.iterdir() if path.is_dir()):
            if school and directory.name != school:
                continue
            items.append(
                DiscoveredItem(
                    connector_id=self.connector_id,
                    external_id=directory.name,
                    source_url=ASSIST_HOME,
                    institution_slug=directory.name,
                )
            )
        return items

    def fetch(self, item: DiscoveredItem) -> FetchedPayload:
        if self._fixture_dir is None:
            raise SourceUnavailableError(ASSIST_ACCESS_NOTE)
        fixture = self._fixture_dir / f"assist-{item.external_id}.json"
        if not fixture.is_file():
            return FetchedPayload(item=item, http_status=599, body="", content_sha256="")
        body = fixture.read_text(encoding="utf-8")
        return FetchedPayload(item=item, http_status=200, body=body, content_sha256=_sha256(body))

    def extract(self, fetched: FetchedPayload) -> ExtractedRecord:
        if not fetched.body:
            return ExtractedRecord(item=fetched.item, payload={})
        try:
            payload = json.loads(fetched.body)
        except json.JSONDecodeError:
            payload = None
        # A payload without a list of agreements becomes one quarantined claim in emit_claims.
        return ExtractedRecord(item=fetched.item, payload=payload if isinstance(payload, dict) else {"agreements": None})

    def emit_claims(self, extracted: ExtractedRecord) -> list[Claim]:
        """One claim per agreement, so that each one cites its own page.

        The keys differ from the hand-curated `articulation` field on purpose: that field maps majors
        to rows for every campus, so a single agreement must never replace it.
        """
        if not extracted.payload:
            return []
        slug = extracted.item.institution_slug or extracted.item.external_id
        agreements = extracted.payload.get("agreements")
        if not isinstance(agreements, list):
            return [_claim(slug, "agreement:invalid", agreements, problem="the file has no list of agreements")]
        claims: list[Claim] = []
        seen: set[str] = set()
        for index, agreement in enumerate(agreements):
            key = f"agreement:invalid:{index}"
            problem = _entry_problem(agreement)
            if problem is None:
                named = f"agreement:{agreement['target']}:{agreement['major']}"
                if named in seen:
                    problem = f"more than one entry for {named}"
                else:
                    seen.add(named)
                    key = named
                    problem = _source_problem(agreement)
            claims.append(_claim(slug, key, agreement, problem=problem))
        return claims


def _entry_problem(agreement: Any) -> str | None:
    """Say why an entry cannot be stored under its own key."""
    if not isinstance(agreement, dict):
        return "the entry is not a mapping"
    for name in ("target", "major"):
        value = agreement.get(name)
        if not isinstance(value, str) or len(value) > MAX_SLUG_LENGTH or not SLUG_RE.fullmatch(value):
            return f"{name} is missing or is not a slug"
    return None


def _source_problem(agreement: dict[str, Any]) -> str | None:
    """Say why an entry cannot be traced to one agreement."""
    if not isinstance(agreement.get("courses"), list):
        return "courses must be a list"
    year = agreement.get("academic_year")
    if not isinstance(year, str) or not ACADEMIC_YEAR_RE.fullmatch(year):
        return "academic_year must look like 2024-2025"
    url = agreement.get("url")
    if not isinstance(url, str) or len(url) > MAX_URL_LENGTH or not is_agreement_url(url):
        return "no link to a specific ASSIST agreement"
    return None


def _claim(slug: str, field_key: str, agreement: Any, *, problem: str | None) -> Claim:
    """A claim with a problem is quarantined and keeps the whole entry, so a person can look at it."""
    return Claim(
        institution_slug=slug,
        ipeds_unitid=None,
        cycle_year=agreement["academic_year"] if problem is None else None,
        domain="transfer",
        field_key=field_key,
        value=agreement["courses"] if problem is None else agreement,
        source_tier=AssistOrgConnector.source_tier,
        source_url=agreement["url"] if problem is None else ASSIST_HOME,
        confidence=0.92,
        quarantined=problem is not None,
        quarantine_reason=problem,
    )
