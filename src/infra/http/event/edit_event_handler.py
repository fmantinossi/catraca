from infra.http.types import HttpRequest, HttpResponse, redirect
from usecase.event.edit_event_dto import EditEventInput
from usecase.event.edit_event_usecase import EditEventUseCase


class EditEventHandler:
    def __init__(self, edit_event: EditEventUseCase) -> None:
        self._edit_event = edit_event

    def handle(self, req: HttpRequest) -> HttpResponse:
        event_id = req.params["event_id"]
        self._edit_event.execute(
            EditEventInput(
                actor_id=req.actor_id,
                event_id=event_id,
                name=req.form.get("name", ""),
                starts_at=req.form.get("starts_at", ""),
                venue=req.form.get("venue", ""),
                capacity=req.form.get("capacity", ""),
                price=req.form.get("price", ""),
            )
        )
        return redirect(f"/organizador/eventos/{event_id}")
