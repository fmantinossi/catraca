from infra.http.types import HttpRequest, HttpResponse, redirect
from usecase.event.create_event_dto import CreateEventInput
from usecase.event.create_event_usecase import CreateEventUseCase


class CreateEventHandler:
    def __init__(self, create_event: CreateEventUseCase) -> None:
        self._create_event = create_event

    def handle(self, req: HttpRequest) -> HttpResponse:
        output = self._create_event.execute(
            CreateEventInput(
                actor_id=req.actor_id,
                name=req.form.get("name", ""),
                starts_at=req.form.get("starts_at", ""),
                venue=req.form.get("venue", ""),
                capacity=req.form.get("capacity", ""),
                price=req.form.get("price", ""),
            )
        )
        return redirect(f"/organizador/eventos/{output.event_id}")
