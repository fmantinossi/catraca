from infra.http.types import HttpRequest, HttpResponse, redirect
from usecase.event.publish_event_dto import PublishEventInput
from usecase.event.publish_event_usecase import PublishEventUseCase


class PublishEventHandler:
    def __init__(self, publish_event: PublishEventUseCase) -> None:
        self._publish_event = publish_event

    def handle(self, req: HttpRequest) -> HttpResponse:
        event_id = req.params["event_id"]
        self._publish_event.execute(PublishEventInput(req.actor_id, event_id))
        return redirect(f"/organizador/eventos/{event_id}")
