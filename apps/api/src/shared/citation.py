"""Official sources: as a DTO, as JSON for the web app, and as stored in the data files."""

from dataclasses import dataclass
from typing import Literal, NotRequired, TypedDict

from pydantic import BaseModel

# Set only on a citation that backs a transfer course or pathway. "linked" means the URL opens
# the exact ASSIST agreement; "unverified" means nobody has matched the record to one yet.
AgreementStatus = Literal["linked", "unverified"]


@dataclass(frozen=True)
class CitationDto:
    source_name: str
    source_url: str
    cycle_year: str
    last_verified: str
    snippet: str
    agreement_status: AgreementStatus | None = None


class SourceCitation(BaseModel):
    sourceName: str
    sourceUrl: str
    cycleYear: str
    lastVerified: str
    snippet: str
    agreementStatus: AgreementStatus | None = None


class CatalogCitation(TypedDict):
    sourceName: str
    sourceUrl: str
    cycleYear: str
    lastVerified: str
    snippet: str
    agreementStatus: NotRequired[AgreementStatus]


def citation_to_response(dto: CitationDto) -> SourceCitation:
    return SourceCitation(
        sourceName=dto.source_name,
        sourceUrl=dto.source_url,
        cycleYear=dto.cycle_year,
        lastVerified=dto.last_verified,
        snippet=dto.snippet,
        agreementStatus=dto.agreement_status,
    )


def citation_from_catalog(value: CatalogCitation) -> CitationDto:
    return CitationDto(
        source_name=value["sourceName"],
        source_url=value["sourceUrl"],
        cycle_year=value["cycleYear"],
        last_verified=value["lastVerified"],
        snippet=value["snippet"],
        agreement_status=value.get("agreementStatus"),
    )
