from datetime import datetime

from sqlalchemy import ColumnElement, Engine, RowMapping, and_, case, func, select

from domain._shared.pagination import PageInput, PageOutput
from domain.event.event_id_vo import EventId
from domain.event.event_queries import EventView
from domain.event.event_status_vo import EventStatus
from domain.user.user_id_vo import UserId
from infra.persistence.event_tables import events
from infra.persistence.ticket_tables import occupies_seat, tickets
from infra.persistence.transaction_context import current_connection

_OCCUPIED = (
    select(func.count())
    .select_from(tickets)
    .where(tickets.c.event_id == events.c.id, occupies_seat)
    .correlate(events)
    .scalar_subquery()
)
# Lotacao e ocupadas saem do mesmo comando, para um ou para varios eventos: numeros coerentes.
_AVAILABLE = case(
    (events.c.status == EventStatus.CANCELLED.value, 0), else_=events.c.capacity - _OCCUPIED
).label("available_seats")


class EventSqlAlchemyQueries:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def list_by_organizer(self, organizer_id: UserId, page: PageInput) -> PageOutput[EventView]:
        owned = events.c.organizer_id == organizer_id.value
        return self._list(owned, page, events.c.created_at.desc())

    def list_on_sale(self, now: datetime, page: PageInput) -> PageOutput[EventView]:
        return self._list(_on_sale(now), page, events.c.starts_at.asc())

    def detail_for_organizer(self, event_id: EventId, organizer_id: UserId) -> EventView | None:
        return self._detail(event_id, events.c.organizer_id == organizer_id.value)

    def on_sale_detail(self, event_id: EventId, now: datetime) -> EventView | None:
        return self._detail(event_id, _on_sale(now))

    def _list(
        self, condition: ColumnElement[bool], page: PageInput, order: ColumnElement[object]
    ) -> PageOutput[EventView]:
        # O id desempata, para que nenhum evento se repita ou suma entre paginas.
        rows = (
            select(events, _AVAILABLE)
            .where(condition)
            .order_by(order, events.c.id)
            .limit(page.page_size)
            .offset(page.offset)
        )
        count = select(func.count()).select_from(events).where(condition)
        with current_connection(self._engine) as connection:
            return PageOutput(
                items=[_to_view(row) for row in connection.execute(rows).mappings()],
                page=page.page,
                page_size=page.page_size,
                total=connection.execute(count).scalar_one(),
            )

    def _detail(self, event_id: EventId, condition: ColumnElement[bool]) -> EventView | None:
        statement = select(events, _AVAILABLE).where(events.c.id == event_id.value, condition)
        with current_connection(self._engine) as connection:
            row = connection.execute(statement).mappings().one_or_none()
        return None if row is None else _to_view(row)


def _on_sale(now: datetime) -> ColumnElement[bool]:
    """Event.is_on_sale em SQL."""
    return and_(events.c.status == EventStatus.PUBLISHED.value, events.c.starts_at > now)


def _to_view(row: RowMapping) -> EventView:
    return EventView(
        id=row["id"],
        organizer_id=row["organizer_id"],
        name=row["name"],
        starts_at=row["starts_at"],
        venue=row["venue"],
        capacity=row["capacity"],
        price_cents=row["price_cents"],
        status=EventStatus.create(row["status"]),
        available_seats=row["available_seats"],
    )
