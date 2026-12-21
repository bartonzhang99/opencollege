from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx
import yaml

from kb_pipeline.connectors.base import Claim, DiscoveredItem, ExtractedRecord, FetchedPayload
from kb_pipeline.paths import resolve_data_root
from kb_pipeline.safety import assert_safe_fetch_url

SCORECARD_HOST = "api.data.gov"
SCORECARD_BASE = "https://api.data.gov/ed/collegescorecard/v1/schools"


class ScorecardMismatchError(ValueError):
    """Raised when Scorecard results do not contain the requested IPEDS UNITID."""


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_unitid_catalog(data_root: Path | None = None) -> dict[int, str]:
    root = data_root or resolve_data_root()
    mapping: dict[int, str] = {}
    for folder in ("universities", "community-colleges"):
        base = root / "overrides" / folder
        if not base.is_dir():
            continue
        for directory in sorted(path for path in base.iterdir() if path.is_dir()):
            profile_path = directory / "profile.yaml"
            if not profile_path.is_file():
                continue
            profile = yaml.safe_load(profile_path.read_text(encoding="utf-8")) or {}
            unitid = profile.get("ipeds_unitid")
            slug = profile.get("slug") or directory.name
            if isinstance(unitid, int):
                mapping[unitid] = str(slug)
    return mapping


class CollegeScorecardConnector:
    connector_id = "college_scorecard"
    source_tier = "ipeds_scorecard"

    def __init__(
        self,
        *,
        fixture_path: Path | None = None,
        api_key: str | None = None,
        client: httpx.Client | None = None,
        data_root: Path | None = None,
    ) -> None:
        self._fixture_path = fixture_path
        self._api_key = api_key if api_key is not None else os.environ.get("COLLEGE_SCORECARD_API_KEY", "")
        self._client = client
        self._unitids = load_unitid_catalog(data_root)

    def discover(self, school: str | None = None) -> list[DiscoveredItem]:
        items: list[DiscoveredItem] = []
        for unitid, slug in sorted(self._unitids.items(), key=lambda item: item[1]):
            if school and slug != school:
                continue
            items.append(
                DiscoveredItem(
                    connector_id=self.connector_id,
                    external_id=str(unitid),
                    source_url=f"{SCORECARD_BASE}?id={unitid}",
                    institution_slug=slug,
                )
            )
        return items

    def fetch(self, item: DiscoveredItem) -> FetchedPayload:
        if self._fixture_path is not None:
            body = self._fixture_path.read_text(encoding="utf-8")
            return FetchedPayload(item=item, http_status=200, body=body, content_sha256=_sha256(body))
        params = {
            "id": item.external_id,
            "fields": "id,school.name,latest.admissions.admission_rate.overall,latest.cost.tuition.out_of_state",
        }
        if self._api_key:
            params["api_key"] = self._api_key
        url = f"{SCORECARD_BASE}?{urlencode(params)}"
        assert_safe_fetch_url(url)
        client = self._client or httpx.Client(timeout=20, follow_redirects=False)
        close = self._client is None
        try:
            delay = 0.5
            for _ in range(4):
                response = client.get(url, follow_redirects=False)
                if response.status_code == 429:
                    time.sleep(delay)
                    delay *= 2
                    continue
                if response.is_redirect:
                    return FetchedPayload(item=item, http_status=599, body="", content_sha256="")
                body = response.text
                return FetchedPayload(
                    item=item,
                    http_status=response.status_code,
                    body=body,
                    content_sha256=_sha256(body) if response.status_code < 400 else "",
                )
            return FetchedPayload(item=item, http_status=429, body="", content_sha256="")
        except httpx.HTTPError:
            return FetchedPayload(item=item, http_status=599, body="", content_sha256="")
        finally:
            if close:
                client.close()

    def extract(self, fetched: FetchedPayload) -> ExtractedRecord:
        payload: dict[str, Any] = json.loads(fetched.body) if fetched.body else {}
        results = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(results, list):
            raise ScorecardMismatchError(f"scorecard response missing results for {fetched.item.external_id}")
        for row in results:
            if str(row.get("id")) == fetched.item.external_id:
                return ExtractedRecord(item=fetched.item, payload=row)
        raise ScorecardMismatchError(
            f"scorecard UNITID mismatch: expected {fetched.item.external_id} for {fetched.item.institution_slug}"
        )

    def emit_claims(self, extracted: ExtractedRecord) -> list[Claim]:
        slug = extracted.item.institution_slug or ""
        unitid = extracted.payload.get("id")
        if str(unitid) != extracted.item.external_id:
            raise ScorecardMismatchError(
                f"scorecard UNITID mismatch: expected {extracted.item.external_id}, got {unitid}"
            )
        rate = extracted.payload.get("latest.admissions.admission_rate.overall")
        tuition = extracted.payload.get("latest.cost.tuition.out_of_state")
        claims: list[Claim] = []
        if rate is not None:
            claims.append(
                Claim(
                    institution_slug=slug,
                    ipeds_unitid=int(unitid),
                    cycle_year="Fall 2028",
                    domain="admissions",
                    field_key="acceptance_rate",
                    value=rate,
                    source_tier=self.source_tier,
                    source_url="https://collegescorecard.ed.gov/",
                    confidence=0.9,
                )
            )
        if tuition is not None:
            claims.append(
                Claim(
                    institution_slug=slug,
                    ipeds_unitid=int(unitid),
                    cycle_year="Fall 2028",
                    domain="admissions",
                    field_key="tuition_usd",
                    value=tuition,
                    source_tier=self.source_tier,
                    source_url="https://collegescorecard.ed.gov/",
                    confidence=0.88,
                )
            )
        return claims
