from infra.http.types import HttpRequest, HttpResponse
from infra.http.views import Views
from usecase.event.get_storefront_event_dto import GetStorefrontEventInput
from usecase.event.get_storefront_event_usecase import GetStorefrontEventUseCase


class ShowStorefrontEventHandler:
    def __init__(self, views: Views, get_event: GetStorefrontEventUseCase) -> None:
        self._views = views
        self._get_event = get_event

    def handle(self, req: HttpRequest) -> HttpResponse:
        event = self._get_event.execute(GetStorefrontEventInput(req.params["event_id"]))
        return HttpResponse(200, self._views.render("event/event.html", req, event=event))
