import re
from dataclasses import dataclass
from typing import Self

from domain.user.errors import InvalidEmailError

_LABEL = r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
_PATTERN = re.compile(rf"[a-z0-9.!#$%&'*+/=?^_`{{|}}~-]+@{_LABEL}(?:\.{_LABEL})+")
_MAX_LENGTH = 254


@dataclass(frozen=True, slots=True)
class Email:
    """Sempre em minusculas: `Ana@x.com` e `ana@x.com` sao o mesmo e-mail."""

    value: str

    @classmethod
    def create(cls, raw: str) -> Self:
        value = raw.strip().lower()
        if len(value) > _MAX_LENGTH or not _PATTERN.fullmatch(value):
            raise InvalidEmailError
        return cls(value)

    @classmethod
    def restore(cls, value: str) -> Self:
        return cls(value)
