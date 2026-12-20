from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx

from kb_pipeline.connectors.base import Claim, DiscoveredItem, ExtractedRecord, FetchedPayload
from kb_pipeline.safety import assert_safe_fetch_url

SCORECARD_HOST = "api.data.gov"
SCORECARD_BASE = "https://api.data.gov/ed/collegescorecard/v1/schools"
UNITID_TO_SLUG = {
    110635: "uc-berkeley",
    110662: "ucla",
    110680: "ucsd",
    110644: "uc-davis",
    243744: "stanford",
    166683: "mit",
}


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class CollegeScorecardConnector:
    connector_id = "college_scorecard"
    source_tier = "ipeds_scorecard"

    def __init__(
        self,
        *,
        fixture_path: Path | None = None,
        api_key: str | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._fixture_path = fixture_path
        self._api_key = api_key if api_key is not None else os.environ.get("COLLEGE_SCORECARD_API_KEY", "")
        self._client = client

    def discover(self, school: str | None = None) -> list[DiscoveredItem]:
        slugs = [school] if school else sorted(set(UNITID_TO_SLUG.values()))
        items: list[DiscoveredItem] = []
        for slug in slugs:
            unitid = next((key for key, value in UNITID_TO_SLUG.items() if value == slug), None)
            if unitid is None and school:
                continue
            external_id = str(unitid or slug)
            items.append(
                DiscoveredItem(
                    connector_id=self.connector_id,
                    external_id=external_id,
                    source_url=f"{SCORECARD_BASE}?id={external_id}",
                    institution_slug=slug,
                )
            )
        return items

    def fetch(self, item: DiscoveredItem) -> FetchedPayload:
        if self._fixture_path is not None:
            body = self._fixture_path.read_text(encoding="utf-8")
            return FetchedPayload(item=item, http_status=200, body=body, content_sha256=_sha256(body))
        params = {"id": item.external_id, "fields": "id,school.name,latest.admissions.admission_rate.overall,latest.cost.tuition.out_of_state"}
        if self._api_key:
            params["api_key"] = self._api_key
        url = f"{SCORECARD_BASE}?{urlencode(params)}"
        assert_safe_fetch_url(url)
        client = self._client or httpx.Client(timeout=20, follow_redirects=False)
        close = self._client is None
        try:
            response = client.get(url, follow_redirects=False)
            if response.is_redirect:
                return FetchedPayload(item=item, http_status=599, body="", content_sha256="")
            body = response.text
            return FetchedPayload(
                item=item,
                http_status=response.status_code,
                body=body,
                content_sha256=_sha256(body) if response.status_code < 400 else "",
            )
        except httpx.HTTPError:
            return FetchedPayload(item=item, http_status=599, body="", content_sha256="")
        finally:
            if close:
                client.close()

    def extract(self, fetched: FetchedPayload) -> ExtractedRecord:
        payload: dict[str, Any] = json.loads(fetched.body) if fetched.body else {}
        results = payload.get("results") if isinstance(payload, dict) else None
        match: dict[str, Any] = {}
        if isinstance(results, list):
            for row in results:
                if str(row.get("id")) == fetched.item.external_id:
                    match = row
                    break
            if not match and results:
                match = results[0] if isinstance(results[0], dict) else {}
        return ExtractedRecord(item=fetched.item, payload=match)

    def emit_claims(self, extracted: ExtractedRecord) -> list[Claim]:
        slug = extracted.item.institution_slug or ""
        unitid = extracted.payload.get("id")
        rate = extracted.payload.get("latest.admissions.admission_rate.overall")
        tuition = extracted.payload.get("latest.cost.tuition.out_of_state")
        claims: list[Claim] = []
        if rate is not None:
            claims.append(
                Claim(
                    institution_slug=slug,
                    ipeds_unitid=int(unitid) if unitid is not None else None,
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
                    ipeds_unitid=int(unitid) if unitid is not None else None,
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
