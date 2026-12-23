from dataclasses import dataclass
from typing import Self

from domain._shared.id_vo import Id


@dataclass(frozen=True, slots=True)
class ChargeId(Id):
    @classmethod
    def create(cls, raw: str) -> Self:
        return cls(Id.create(raw).value)
