import hashlib
import hmac
import secrets
from dataclasses import dataclass
from typing import Self

from domain.user.errors import WeakPasswordError

_MIN_LENGTH = 8
_SALT_BYTES = 16


@dataclass(frozen=True, slots=True)
class HashedPassword:
    """scrypt com sal por usuario, guardado como `sal$hash` em hexadecimal."""

    value: str

    @classmethod
    def create(cls, raw: str) -> Self:
        if len(raw) < _MIN_LENGTH:
            raise WeakPasswordError
        salt = secrets.token_bytes(_SALT_BYTES)
        return cls(f"{salt.hex()}${_digest(raw, salt).hex()}")

    @classmethod
    def restore(cls, value: str) -> Self:
        return cls(value)

    def matches(self, raw: str) -> bool:
        salt, expected = (bytes.fromhex(part) for part in self.value.split("$"))
        return hmac.compare_digest(_digest(raw, salt), expected)


def _digest(raw: str, salt: bytes) -> bytes:
    return hashlib.scrypt(raw.encode(), salt=salt, n=2**14, r=8, p=1)
