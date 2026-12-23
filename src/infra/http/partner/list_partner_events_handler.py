import sys

from domain._shared.pagination import PageInput
from domain.event.event_queries import EventView
from domain.event.starts_at_vo import TIMEZONE
from infra.http.types import HttpRequest, HttpResponse
from usecase.event.list_storefront_events_dto import ListStorefrontEventsInput
from usecase.event.list_storefront_events_usecase import ListStorefrontEventsUseCase

# O contrato nao preve paginacao: todos os eventos a venda saem em uma unica pagina.
_ALL = PageInput(page=1, page_size=sys.maxsize)


class ListPartnerEventsHandler:
    def __init__(self, list_events: ListStorefrontEventsUseCase) -> None:
        self._list_events = list_events

    def handle(self, req: HttpRequest) -> HttpResponse:
        events = self._list_events.execute(ListStorefrontEventsInput(_ALL)).items
        return HttpResponse(200, [_to_item(event) for event in events])


def _to_item(event: EventView) -> dict[str, object]:
    return {
        "id": event.id,
        "name": event.name,
        "startsAt": event.starts_at.astimezone(TIMEZONE).isoformat(timespec="seconds"),
        "priceCents": event.price_cents,
        "availableSeats": event.available_seats,
    }
