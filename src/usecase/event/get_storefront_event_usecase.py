from domain.event.errors import EventNotFoundError
from domain.event.event_id_vo import EventId
from domain.event.event_queries import EventQueries, EventView
from usecase.event.get_storefront_event_dto import GetStorefrontEventInput


class GetStorefrontEventUseCase:
    """Rascunho e cancelado nao existem para o publico."""

    def __init__(self, events: EventQueries) -> None:
        self._events = events

    def execute(self, data: GetStorefrontEventInput) -> EventView:
        event = self._events.published_detail(EventId.create(data.event_id))
        if event is None:
            raise EventNotFoundError
        return event
