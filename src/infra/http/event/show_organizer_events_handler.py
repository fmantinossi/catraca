from infra.http.page_query import page_input
from infra.http.types import HttpRequest, HttpResponse
from infra.http.views import Views
from usecase.event.list_organizer_events_dto import ListOrganizerEventsInput
from usecase.event.list_organizer_events_usecase import ListOrganizerEventsUseCase


class ShowOrganizerEventsHandler:
    def __init__(self, views: Views, list_events: ListOrganizerEventsUseCase) -> None:
        self._views = views
        self._list_events = list_events

    def handle(self, req: HttpRequest) -> HttpResponse:
        events = self._list_events.execute(ListOrganizerEventsInput(req.actor_id, page_input(req)))
        return HttpResponse(
            200, self._views.render("organizer/event_list.html", req, events=events)
        )
