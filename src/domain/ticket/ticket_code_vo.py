import re
import secrets
from dataclasses import dataclass
from typing import Self

from domain.ticket.errors import InvalidTicketCodeError

# Sem 0, O, 1, I e L, que se confundem na leitura.
_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
_LENGTH = 8
_PATTERN = re.compile(rf"[{_ALPHABET}]{{{_LENGTH}}}")


@dataclass(frozen=True, slots=True)
class TicketCode:
    value: str

    @classmethod
    def generate(cls) -> Self:
        return cls("".join(secrets.choice(_ALPHABET) for _ in range(_LENGTH)))

    @classmethod
    def create(cls, raw: str) -> Self:
        """Codigo digitado: aceita minusculas e espacos nas pontas."""
        value = raw.strip().upper()
        if not _PATTERN.fullmatch(value):
            raise InvalidTicketCodeError
        return cls(value)

    @classmethod
    def restore(cls, value: str) -> Self:
        return cls(value)
