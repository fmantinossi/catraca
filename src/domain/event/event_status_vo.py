from enum import StrEnum
from typing import Self


class EventStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CANCELLED = "cancelled"

    @classmethod
    def create(cls, raw: str) -> Self:
        return cls(raw)
