"""Official sources: as a DTO, as JSON for the web app, and as stored in the data files."""

from dataclasses import dataclass
from typing import TypedDict

from pydantic import BaseModel


@dataclass(frozen=True)
class CitationDto:
    source_name: str
    source_url: str
    cycle_year: str
    last_verified: str
    snippet: str


class SourceCitation(BaseModel):
    sourceName: str
    sourceUrl: str
    cycleYear: str
    lastVerified: str
    snippet: str


class CatalogCitation(TypedDict):
    sourceName: str
    sourceUrl: str
    cycleYear: str
    lastVerified: str
    snippet: str


def citation_to_response(dto: CitationDto) -> SourceCitation:
    return SourceCitation(
        sourceName=dto.source_name,
        sourceUrl=dto.source_url,
        cycleYear=dto.cycle_year,
        lastVerified=dto.last_verified,
        snippet=dto.snippet,
    )


def citation_from_catalog(value: CatalogCitation) -> CitationDto:
    return CitationDto(
        source_name=value["sourceName"],
        source_url=value["sourceUrl"],
        cycle_year=value["cycleYear"],
        last_verified=value["lastVerified"],
        snippet=value["snippet"],
    )
