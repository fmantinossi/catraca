from infra.http.types import HttpRequest, HttpResponse, redirect
from usecase.event.cancel_event_dto import CancelEventInput
from usecase.event.cancel_event_usecase import CancelEventUseCase


class CancelEventHandler:
    def __init__(self, cancel_event: CancelEventUseCase) -> None:
        self._cancel_event = cancel_event

    def handle(self, req: HttpRequest) -> HttpResponse:
        event_id = req.params["event_id"]
        self._cancel_event.execute(CancelEventInput(req.actor_id, event_id))
        return redirect(f"/organizador/eventos/{event_id}")
