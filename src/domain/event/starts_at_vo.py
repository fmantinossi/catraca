import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Self
from zoneinfo import ZoneInfo

from domain.event.errors import InvalidStartsAtError

TIMEZONE = ZoneInfo("America/Sao_Paulo")
# Formato de <input type="datetime-local">, com precisao de minutos.
_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::00)?")


@dataclass(frozen=True, slots=True)
class StartsAt:
    """Instante de inicio. O texto digitado e hora local de Sao Paulo; o valor fica em UTC."""

    value: datetime

    @classmethod
    def create(cls, raw: str) -> Self:
        text = raw.strip()
        if not _PATTERN.fullmatch(text):
            raise InvalidStartsAtError
        try:
            local = datetime.fromisoformat(text).replace(tzinfo=TIMEZONE)
            return cls(local.astimezone(UTC))
        except (ValueError, OverflowError):
            # Data inexistente (30 de fevereiro) ou fora do intervalo representavel em UTC.
            raise InvalidStartsAtError from None

    @classmethod
    def restore(cls, value: datetime) -> Self:
        return cls(value)
