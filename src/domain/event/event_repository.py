from typing import Protocol

from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId


class EventRepository(Protocol):
    def find_by_id(self, event_id: EventId) -> Event | None: ...

    def find_by_id_for_update(self, event_id: EventId) -> Event | None:
        """Le o evento e o trava ate o fim da transacao. Chame dentro de UnitOfWork.run."""
        ...

    def save(self, event: Event) -> None:
        """Upsert por id."""
        ...

    def delete(self, event_id: EventId) -> None: ...
