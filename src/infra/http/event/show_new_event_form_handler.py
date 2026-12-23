from infra.http.types import HttpRequest, HttpResponse
from infra.http.views import Views


class ShowNewEventFormHandler:
    def __init__(self, views: Views) -> None:
        self._views = views

    def handle(self, req: HttpRequest) -> HttpResponse:
        return HttpResponse(200, self._views.render("organizer/event_new.html", req))
