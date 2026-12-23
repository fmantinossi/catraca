from datetime import datetime
from typing import Self

from domain.payment.charge_id_vo import ChargeId
from domain.payment.charge_outcome_vo import ChargeOutcome
from domain.ticket.ticket_id_vo import TicketId


class Charge:
    """Cobranca de um ingresso: o que o gateway vai responder e a partir de quando."""

    def __init__(
        self,
        charge_id: ChargeId,
        ticket_id: TicketId,
        outcome: ChargeOutcome,
        due_at: datetime,
        settled_at: datetime | None,
    ) -> None:
        self._id = charge_id
        self._ticket_id = ticket_id
        self._outcome = outcome
        self._due_at = due_at
        self._settled_at = settled_at

    @classmethod
    def create(cls, *, ticket_id: TicketId, outcome: ChargeOutcome, due_at: datetime) -> Self:
        return cls(ChargeId.generate(), ticket_id, outcome, due_at, None)

    @classmethod
    def restore(
        cls,
        *,
        charge_id: str,
        ticket_id: str,
        outcome: str,
        due_at: datetime,
        settled_at: datetime | None,
    ) -> Self:
        return cls(
            ChargeId.create(charge_id),
            TicketId.create(ticket_id),
            ChargeOutcome.create(outcome),
            due_at,
            settled_at,
        )

    def settle(self, now: datetime) -> None:
        """Resposta tratada, tenha ou nao mudado o ingresso. Nao volta a ser aplicada."""
        self._settled_at = now

    @property
    def id(self) -> ChargeId:
        return self._id

    @property
    def ticket_id(self) -> TicketId:
        return self._ticket_id

    @property
    def outcome(self) -> ChargeOutcome:
        return self._outcome

    @property
    def due_at(self) -> datetime:
        return self._due_at

    @property
    def settled_at(self) -> datetime | None:
        return self._settled_at
