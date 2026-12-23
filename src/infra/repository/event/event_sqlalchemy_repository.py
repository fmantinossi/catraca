from sqlalchemy import Engine, Select, delete, select
from sqlalchemy.dialects.postgresql import insert

from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId
from infra.persistence.event_tables import events
from infra.persistence.transaction_context import current_connection
from infra.repository.event.event_mapper import EventMapper


class EventSqlAlchemyRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def find_by_id(self, event_id: EventId) -> Event | None:
        return self._find(select(events).where(events.c.id == event_id.value))

    def find_by_id_for_update(self, event_id: EventId) -> Event | None:
        return self._find(select(events).where(events.c.id == event_id.value).with_for_update())

    def save(self, event: Event) -> None:
        row = EventMapper.to_row(event)
        statement = (
            insert(events).values(row).on_conflict_do_update(index_elements=["id"], set_=row)
        )
        with current_connection(self._engine) as connection:
            connection.execute(statement)

    def delete(self, event_id: EventId) -> None:
        with current_connection(self._engine) as connection:
            connection.execute(delete(events).where(events.c.id == event_id.value))

    def _find(self, statement: Select[*tuple[object, ...]]) -> Event | None:
        with current_connection(self._engine) as connection:
            row = connection.execute(statement).mappings().one_or_none()
        return None if row is None else EventMapper.to_domain(row)
