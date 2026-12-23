import re
from dataclasses import dataclass, field
from typing import Self

from domain.payment.errors import InvalidCardNumberError

_PATTERN = re.compile(r"[0-9]{16}")


@dataclass(frozen=True, slots=True)
class CardNumber:
    """So existe durante a compra: nao e gravado e nao aparece em repr nem em log."""

    value: str = field(repr=False)

    @classmethod
    def create(cls, raw: str) -> Self:
        if not _PATTERN.fullmatch(raw):
            raise InvalidCardNumberError
        return cls(raw)

    @property
    def last_four(self) -> str:
        return self.value[-4:]
