from collections.abc import Callable
from datetime import datetime

from domain._shared.pagination import PageOutput
from domain.event.event_queries import EventQueries, EventView
from usecase.event.list_storefront_events_dto import ListStorefrontEventsInput


class ListStorefrontEventsUseCase:
    def __init__(self, events: EventQueries, clock: Callable[[], datetime]) -> None:
        self._events = events
        self._clock = clock

    def execute(self, data: ListStorefrontEventsInput) -> PageOutput[EventView]:
        return self._events.list_on_sale(self._clock(), data.page)
