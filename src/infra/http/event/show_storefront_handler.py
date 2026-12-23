from infra.http.page_query import page_input
from infra.http.types import HttpRequest, HttpResponse
from infra.http.views import Views
from usecase.event.list_storefront_events_dto import ListStorefrontEventsInput
from usecase.event.list_storefront_events_usecase import ListStorefrontEventsUseCase


class ShowStorefrontHandler:
    def __init__(self, views: Views, list_events: ListStorefrontEventsUseCase) -> None:
        self._views = views
        self._list_events = list_events

    def handle(self, req: HttpRequest) -> HttpResponse:
        events = self._list_events.execute(ListStorefrontEventsInput(page_input(req)))
        return HttpResponse(200, self._views.render("event/storefront.html", req, events=events))
