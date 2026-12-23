from sqlalchemy import Engine, RowMapping, func, select

from domain._shared.pagination import PageInput, PageOutput
from domain.event.event_id_vo import EventId
from domain.ticket.ticket_id_vo import TicketId
from domain.ticket.ticket_queries import EventDashboard, PurchasedTicketView, TicketView
from domain.ticket.ticket_status_vo import TicketStatus
from domain.user.user_id_vo import UserId
from infra.persistence.event_tables import events
from infra.persistence.ticket_tables import available_seats, occupies_seat, tickets
from infra.persistence.transaction_context import current_connection


class TicketSqlAlchemyQueries:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def count_occupied(self, event_id: EventId) -> int:
        statement = (
            select(func.count())
            .select_from(tickets)
            .where(tickets.c.event_id == event_id.value, occupies_seat)
        )
        with current_connection(self._engine) as connection:
            return connection.execute(statement).scalar_one()

    def list_by_buyer(
        self, buyer_user_id: UserId, page: PageInput
    ) -> PageOutput[PurchasedTicketView]:
        bought = tickets.c.buyer_user_id == buyer_user_id.value
        rows = (
            select(
                tickets.c.id,
                tickets.c.code,
                tickets.c.status,
                tickets.c.price_paid_cents,
                events.c.name,
                events.c.starts_at,
                events.c.venue,
            )
            .join(events, events.c.id == tickets.c.event_id)
            .where(bought)
            .order_by(tickets.c.created_at.desc(), tickets.c.id)
            .limit(page.page_size)
            .offset(page.offset)
        )
        count = select(func.count()).select_from(tickets).where(bought)
        with current_connection(self._engine) as connection:
            return PageOutput(
                items=[_to_view(row) for row in connection.execute(rows).mappings()],
                page=page.page,
                page_size=page.page_size,
                total=connection.execute(count).scalar_one(),
            )

    def detail(self, ticket_id: TicketId) -> TicketView | None:
        statement = select(tickets).where(tickets.c.id == ticket_id.value)
        with current_connection(self._engine) as connection:
            row = connection.execute(statement).mappings().one_or_none()
        if row is None:
            return None
        return TicketView(
            id=row["id"],
            code=row["code"],
            event_id=row["event_id"],
            status=TicketStatus.create(row["status"]),
            checked_in=row["checked_in_at"] is not None,
        )

    def event_dashboard(self, event_id: EventId, organizer_id: UserId) -> EventDashboard | None:
        # Um comando so: em READ COMMITTED, cada comando ve um instante diferente.
        confirmed = tickets.c.status == TicketStatus.CONFIRMED.value
        statement = (
            select(
                func.count().filter(confirmed).label("confirmed"),
                func.count()
                .filter(tickets.c.status == TicketStatus.PENDING.value)
                .label("pending"),
                func.count()
                .filter(confirmed, tickets.c.checked_in_at.is_not(None))
                .label("checked_in"),
                available_seats,
                func.coalesce(func.sum(tickets.c.price_paid_cents).filter(confirmed), 0).label(
                    "revenue_cents"
                ),
                func.count()
                .filter(tickets.c.status == TicketStatus.REFUNDED.value)
                .label("refunded"),
            )
            .select_from(events.outerjoin(tickets, tickets.c.event_id == events.c.id))
            .where(events.c.id == event_id.value, events.c.organizer_id == organizer_id.value)
            .group_by(events.c.id)
        )
        with current_connection(self._engine) as connection:
            row = connection.execute(statement).mappings().one_or_none()
        return None if row is None else EventDashboard(**row)


def _to_view(row: RowMapping) -> PurchasedTicketView:
    return PurchasedTicketView(
        id=row["id"],
        code=row["code"],
        status=TicketStatus.create(row["status"]),
        price_paid_cents=row["price_paid_cents"],
        event_name=row["name"],
        event_starts_at=row["starts_at"],
        event_venue=row["venue"],
    )
