from enum import StrEnum
from typing import Self


class ChargeOutcome(StrEnum):
    APPROVED = "approved"
    DECLINED = "declined"

    @classmethod
    def create(cls, raw: str) -> Self:
        return cls(raw)
