"""Bilingual text: as a DTO, as JSON for the web app, and as stored in the data files."""

from dataclasses import dataclass
from typing import TypedDict

from pydantic import BaseModel, ConfigDict, Field


@dataclass(frozen=True)
class LocalizedTextDto:
    en: str
    zh_hans: str


class LocalizedText(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    en: str
    zh_hans: str = Field(alias="zh-Hans")


class CatalogText(TypedDict):
    en: str
    zh_Hans: str


def localized(en: str, zh: str) -> LocalizedText:
    return LocalizedText.model_validate({"en": en, "zh-Hans": zh})


def localized_to_response(dto: LocalizedTextDto) -> LocalizedText:
    return localized(dto.en, dto.zh_hans)


def localized_from_catalog(value: CatalogText) -> LocalizedTextDto:
    return LocalizedTextDto(en=value["en"], zh_hans=value["zh_Hans"])
