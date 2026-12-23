from enum import StrEnum
from typing import Self


class TicketStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    DECLINED = "declined"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"

    @classmethod
    def create(cls, raw: str) -> Self:
        return cls(raw)


# R05: os status que ocupam vaga. Toda contagem de vagas parte daqui.
OCCUPYING_STATUSES = frozenset({TicketStatus.PENDING, TicketStatus.CONFIRMED})
