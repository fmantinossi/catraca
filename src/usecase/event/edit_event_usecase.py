from collections.abc import Callable
from datetime import datetime

from domain._shared.unit_of_work import UnitOfWork
from domain.event.errors import EventNotFoundError
from domain.event.event_id_vo import EventId
from domain.event.event_repository import EventRepository
from domain.ticket.ticket_queries import TicketQueries
from domain.user.user_id_vo import UserId
from usecase.event.edit_event_dto import EditEventInput


class EditEventUseCase:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        events: EventRepository,
        ticket_queries: TicketQueries,
        clock: Callable[[], datetime],
    ) -> None:
        self._unit_of_work = unit_of_work
        self._events = events
        self._ticket_queries = ticket_queries
        self._clock = clock

    def execute(self, data: EditEventInput) -> None:
        def work() -> None:
            # A posse vem antes da validacao: um erro de campo revelaria que o evento existe.
            event = self._events.find_by_id_for_update(EventId.create(data.event_id))
            if event is None or not event.is_owned_by(UserId.create(data.actor_id)):
                raise EventNotFoundError
            event.edit(
                name=data.name,
                starts_at=data.starts_at,
                venue=data.venue,
                capacity=data.capacity,
                price=data.price,
                # Com o evento travado, nenhuma compra entra entre a contagem e a gravacao.
                occupied_seats=self._ticket_queries.count_occupied(event.id),
                now=self._clock(),
            )
            self._events.save(event)

        self._unit_of_work.run(work)
