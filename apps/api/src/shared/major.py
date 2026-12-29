from collections.abc import Iterable
from typing import TypedDict

from pydantic import BaseModel

from src.shared.localized import CatalogText, LocalizedText


class MajorRecord(TypedDict):
    slug: str
    name: CatalogText


class MajorOption(BaseModel):
    slug: str
    name: LocalizedText


def find_major(majors: Iterable[MajorRecord], slug: str) -> MajorRecord | None:
    return next((major for major in majors if major["slug"] == slug), None)
