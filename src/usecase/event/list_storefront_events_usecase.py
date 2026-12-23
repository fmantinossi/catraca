from domain._shared.pagination import PageOutput
from domain.event.event_queries import EventQueries, EventView
from usecase.event.list_storefront_events_dto import ListStorefrontEventsInput


class ListStorefrontEventsUseCase:
    def __init__(self, events: EventQueries) -> None:
        self._events = events

    def execute(self, data: ListStorefrontEventsInput) -> PageOutput[EventView]:
        return self._events.list_published(data.page)
