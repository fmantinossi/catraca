from domain._shared.unit_of_work import UnitOfWork
from domain.event.errors import EventNotFoundError
from domain.event.event_id_vo import EventId
from domain.event.event_repository import EventRepository
from domain.ticket.ticket_repository import TicketRepository
from domain.user.user_id_vo import UserId
from usecase.event.cancel_event_dto import CancelEventInput


class CancelEventUseCase:
    """Cancela o evento e, na mesma transacao, estorna ou cancela os ingressos (R11)."""

    def __init__(
        self, unit_of_work: UnitOfWork, events: EventRepository, tickets: TicketRepository
    ) -> None:
        self._unit_of_work = unit_of_work
        self._events = events
        self._tickets = tickets

    def execute(self, data: CancelEventInput) -> None:
        def work() -> None:
            # Compra e resposta do gateway travam o mesmo evento: a que veio antes e alcancada
            # abaixo; a que vier depois encontra o evento e os ingressos ja cancelados.
            event = self._events.find_by_id_for_update(EventId.create(data.event_id))
            if event is None or not event.is_owned_by(UserId.create(data.actor_id)):
                raise EventNotFoundError
            event.cancel()
            self._events.save(event)
            self._tickets.cancel_all_of_event(event.id)

        self._unit_of_work.run(work)
