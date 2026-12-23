import re
from dataclasses import dataclass
from typing import Self

from domain.event.errors import InvalidPriceError

# "100", "100,00" e "100.00"; ou "1.234,56". "1.234" e ambiguo (milhar ou tres casas): invalido.
_PLAIN = re.compile(r"([0-9]{1,9})(?:[.,]([0-9]{1,2}))?")
_GROUPED = re.compile(r"([0-9]{1,3}(?:\.[0-9]{3}){1,2}),([0-9]{1,2})")
_MAX_CENTS = 100_000_000


@dataclass(frozen=True, slots=True)
class Price:
    """Centavos inteiros. O texto e convertido sem passar por ponto flutuante."""

    cents: int

    @classmethod
    def create(cls, raw: str) -> Self:
        text = raw.strip()
        match = _PLAIN.fullmatch(text) or _GROUPED.fullmatch(text)
        if match is None:
            raise InvalidPriceError
        reais, decimals = match[1].replace(".", ""), match[2] or ""
        cents = int(reais) * 100 + int(decimals.ljust(2, "0"))
        if not 1 <= cents <= _MAX_CENTS:
            raise InvalidPriceError
        return cls(cents)

    @classmethod
    def restore(cls, cents: int) -> Self:
        return cls(cents)
