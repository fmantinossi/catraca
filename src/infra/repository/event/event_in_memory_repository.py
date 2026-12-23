from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId


class EventInMemoryRepository:
    def __init__(self) -> None:
        # Compartilhado com EventInMemoryQueries.
        self.events: dict[EventId, Event] = {}

    def find_by_id(self, event_id: EventId) -> Event | None:
        return self.events.get(event_id)

    def find_by_id_for_update(self, event_id: EventId) -> Event | None:
        return self.find_by_id(event_id)

    def save(self, event: Event) -> None:
        self.events[event.id] = event

    def delete(self, event_id: EventId) -> None:
        self.events.pop(event_id, None)
