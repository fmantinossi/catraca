from domain.event.errors import EventNotFoundError
from domain.event.event_id_vo import EventId
from domain.event.event_queries import EventQueries, EventView
from domain.user.user_id_vo import UserId
from usecase.event.get_managed_event_dto import GetManagedEventInput


class GetManagedEventUseCase:
    """Evento em qualquer estado, so para o dono."""

    def __init__(self, events: EventQueries) -> None:
        self._events = events

    def execute(self, data: GetManagedEventInput) -> EventView:
        event = self._events.detail_for_organizer(
            EventId.create(data.event_id), UserId.create(data.actor_id)
        )
        if event is None:
            raise EventNotFoundError
        return event
