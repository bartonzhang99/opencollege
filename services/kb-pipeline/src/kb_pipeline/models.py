from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class SourceRecord(BaseModel):
    id: str
    name: str
    url: str
    cycle_year: str
    kind: Literal["admissions", "cds", "ipeds", "assist"]


class FetchResult(BaseModel):
    source_id: str
    url: str
    status_code: int
    body: str
    content_hash: str
    fetched_at: str


class DiffResult(BaseModel):
    source_id: str
    status: Literal["unchanged", "changed", "new", "error"]
    previous_hash: str | None
    content_hash: str | None


class ExtractedFact(BaseModel):
    source_id: str
    source_url: str
    cycle_year: str
    field: str
    value: str
    snippet: str = Field(min_length=8)
    confidence: float = Field(ge=0, le=1)


class VerifiedFact(BaseModel):
    fact: ExtractedFact
    publish_state: Literal["published", "review", "rejected"]
    reasons: list[str]


class PipelineReport(BaseModel):
    fetched: int
    changed: int
    published: int
    review: int
    rejected: int
    facts: list[VerifiedFact]
