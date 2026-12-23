from collections.abc import Callable
from datetime import datetime

from domain._shared.unit_of_work import UnitOfWork
from domain.event.event_repository import EventRepository
from domain.payment.charge_id_vo import ChargeId
from domain.payment.charge_outcome_vo import ChargeOutcome
from domain.payment.charge_repository import ChargeRepository
from domain.ticket.ticket_repository import TicketRepository
from domain.ticket.ticket_status_vo import TicketStatus
from usecase.ticket.settle_charge_dto import SettleChargeInput


class SettleChargeUseCase:
    """Aplica a resposta do gateway a um ingresso. Repetir nao tem efeito."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        events: EventRepository,
        tickets: TicketRepository,
        charges: ChargeRepository,
        clock: Callable[[], datetime],
    ) -> None:
        self._unit_of_work = unit_of_work
        self._events = events
        self._tickets = tickets
        self._charges = charges
        self._clock = clock

    def execute(self, data: SettleChargeInput) -> None:
        def work() -> None:
            charge = self._charges.find_by_id(ChargeId.create(data.charge_id))
            # Lido sem trava, so para saber qual evento travar: evento primeiro, ingresso depois.
            unlocked = None if charge is None else self._tickets.find_by_id(charge.ticket_id)
            if charge is None or unlocked is None:
                return
            self._events.find_by_id_for_update(unlocked.event_id)
            ticket = self._tickets.find_by_id_for_update(unlocked.id)
            # Cancelado enquanto o gateway pensava: a resposta tardia nao muda nada (R11).
            if ticket is not None and ticket.status is TicketStatus.PENDING:
                if charge.outcome is ChargeOutcome.APPROVED:
                    ticket.confirm()
                else:
                    ticket.decline()
                self._tickets.save(ticket)
            charge.settle(self._clock())
            self._charges.save(charge)

        self._unit_of_work.run(work)
