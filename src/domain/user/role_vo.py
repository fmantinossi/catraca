from enum import StrEnum
from typing import Self


class Role(StrEnum):
    PARTICIPANT = "participant"
    ORGANIZER = "organizer"

    @classmethod
    def create(cls, raw: str) -> Self:
        return cls(raw)
