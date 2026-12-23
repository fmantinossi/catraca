from infra.http.types import HttpRequest, HttpResponse
from infra.http.views import Views


class ShowHomeHandler:
    def __init__(self, views: Views) -> None:
        self._views = views

    def handle(self, req: HttpRequest) -> HttpResponse:
        return HttpResponse(200, self._views.render("home.html", req))
