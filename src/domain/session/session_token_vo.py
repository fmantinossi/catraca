import hashlib
import secrets
from dataclasses import dataclass, field
from typing import Self


@dataclass(frozen=True, slots=True)
class SessionToken:
    """O valor so existe no cookie; o banco guarda apenas o hash."""

    value: str = field(repr=False)

    @classmethod
    def generate(cls) -> Self:
        return cls(secrets.token_urlsafe(32))

    @classmethod
    def create(cls, raw: str) -> Self:
        return cls(raw)

    @property
    def hash(self) -> str:
        return hashlib.sha256(self.value.encode()).hexdigest()
