import re
from dataclasses import dataclass
from typing import Self

from domain.event.errors import InvalidCapacityError

_PATTERN = re.compile(r"[0-9]{1,7}")
_MAX = 1_000_000


@dataclass(frozen=True, slots=True)
class Capacity:
    value: int

    @classmethod
    def create(cls, raw: str) -> Self:
        text = raw.strip()
        if not _PATTERN.fullmatch(text) or not 1 <= int(text) <= _MAX:
            raise InvalidCapacityError
        return cls(int(text))

    @classmethod
    def restore(cls, value: int) -> Self:
        return cls(value)
