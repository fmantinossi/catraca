from collections.abc import Callable
from datetime import datetime

from domain.event.event_entity import Event
from domain.event.event_repository import EventRepository
from domain.user.user_id_vo import UserId
from usecase.event.create_event_dto import CreateEventInput, CreateEventOutput


class CreateEventUseCase:
    def __init__(self, events: EventRepository, clock: Callable[[], datetime]) -> None:
        self._events = events
        self._clock = clock

    def execute(self, data: CreateEventInput) -> CreateEventOutput:
        event = Event.create(
            organizer_id=UserId.create(data.actor_id),
            name=data.name,
            starts_at=data.starts_at,
            venue=data.venue,
            capacity=data.capacity,
            price=data.price,
            now=self._clock(),
        )
        self._events.save(event)
        return CreateEventOutput(event_id=event.id.value)
