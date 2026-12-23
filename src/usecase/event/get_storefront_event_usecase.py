from collections.abc import Callable
from datetime import datetime

from domain.event.errors import EventNotFoundError
from domain.event.event_id_vo import EventId
from domain.event.event_queries import EventQueries, EventView
from usecase.event.get_storefront_event_dto import GetStorefrontEventInput


class GetStorefrontEventUseCase:
    """So evento a venda existe para o publico: nao rascunho, cancelado nem ja iniciado."""

    def __init__(self, events: EventQueries, clock: Callable[[], datetime]) -> None:
        self._events = events
        self._clock = clock

    def execute(self, data: GetStorefrontEventInput) -> EventView:
        event = self._events.on_sale_detail(EventId.create(data.event_id), self._clock())
        if event is None:
            raise EventNotFoundError
        return event
