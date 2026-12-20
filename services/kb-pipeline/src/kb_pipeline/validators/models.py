"""Pydantic v2 models for cycle-versioned YAML override files."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class LocalizedName(BaseModel):
    en: str = Field(min_length=1)
    zh_hans: str = Field(min_length=1, alias="zh-Hans")

    model_config = {"populate_by_name": True}


class ProfileOverride(BaseModel):
    ipeds_unitid: int = Field(ge=100000, le=999999)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    name: LocalizedName
    state: str = Field(min_length=2, max_length=2)
    city: str = Field(min_length=1)
    system: str = Field(min_length=1)
    institution_type: Literal["university", "community_college"]
    official_urls: dict[str, HttpUrl]


class DeadlineOverride(BaseModel):
    plan: str = Field(min_length=1)
    date: str = Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
    source: HttpUrl | None = None


class AdmissionsCycleOverride(BaseModel):
    cycle: str = Field(pattern=r"^20[0-9]{2}-[0-9]{2}$")
    cycle_year: str = Field(pattern=r"^(Fall|Spring|Summer|Winter) 20[0-9]{2}$")
    deadlines: list[DeadlineOverride] = Field(min_length=1)
    acceptance_rate: float | None = Field(default=None, ge=0, le=1)
    sources: list[dict[str, object]] = Field(min_length=1)


class TransferArticulationOverride(BaseModel):
    assist_url: str
    tag_participates: bool | None = None
    articulation: dict[str, list[dict[str, object]]] | None = None


class SourcesOverride(BaseModel):
    connectors: list[dict[str, str]] = Field(min_length=1)
    kbSources: list[dict[str, object]] = Field(min_length=1)
