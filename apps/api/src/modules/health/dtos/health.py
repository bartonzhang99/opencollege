from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class DatabaseHealthDto:
    reachable: bool
    dialect: str
    status: Literal["ok", "error"]
