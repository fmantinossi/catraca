from dataclasses import dataclass
from enum import Enum, auto


@dataclass(frozen=True, slots=True)
class CheckInTicketInput:
    actor_id: str
    event_id: str
    code: str


class CheckInResult(Enum):
    """As situacoes de R10, na ordem em que sao avaliadas: vale a primeira verdadeira."""

    INVALID_CODE = auto()
    EVENT_CANCELLED = auto()
    NOT_CONFIRMED = auto()
    ALREADY_USED = auto()
    ADMITTED = auto()
