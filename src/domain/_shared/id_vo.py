from dataclasses import dataclass
from typing import Self
from uuid import UUID, uuid4

from domain._shared.errors import InvalidIdError


@dataclass(frozen=True, slots=True)
class Id:
    """UUID v4 em texto. Cada feature tem o seu subtipo, para o mypy barrar trocas."""

    value: str

    @classmethod
    def generate(cls) -> Self:
        return cls(str(uuid4()))

    @classmethod
    def create(cls, raw: str) -> Self:
        try:
            canonical = str(UUID(raw))
        except ValueError:
            raise InvalidIdError from None
        if canonical != raw.lower():
            raise InvalidIdError
        return cls(canonical)
