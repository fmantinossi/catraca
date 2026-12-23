"""Painel: as mesmas contas no Postgres e nos fakes, com todos os status misturados."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

import pytest
from sqlalchemy import Engine

from domain._shared.errors import NotFoundError
from domain._shared.unit_of_work import UnitOfWork
from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId
from domain.event.event_repository import EventRepository
from domain.event.price_vo import Price
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_queries import EventDashboard, TicketQueries
from domain.ticket.ticket_repository import TicketRepository
from domain.user.email_vo import Email
from domain.user.user_id_vo import UserId
from infra.persistence.in_memory_unit_of_work import InMemoryUnitOfWork
from infra.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from infra.queries.ticket.ticket_in_memory_queries import TicketInMemoryQueries
from infra.queries.ticket.ticket_sqlalchemy_queries import TicketSqlAlchemyQueries
from infra.repository.event.event_in_memory_repository import EventInMemoryRepository
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.ticket.ticket_in_memory_repository import TicketInMemoryRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from usecase.event.cancel_event_dto import CancelEventInput
from usecase.event.cancel_event_usecase import CancelEventUseCase
from usecase.event.get_event_dashboard_dto import GetEventDashboardInput
from usecase.event.get_event_dashboard_usecase import GetEventDashboardUseCase

NOW = datetime.now(UTC)
PublishEvent = Callable[[int], Event]


@dataclass(frozen=True)
class Store:
    unit_of_work: UnitOfWork
    events: EventRepository
    tickets: TicketRepository
    queries: TicketQueries

    def sell(
        self, event: Event, status: str, *, cents: int = 10_000, entered: bool = False
    ) -> None:
        ticket = Ticket.create(
            event_id=event.id,
            buyer_user_id=None,
            buyer_email=Email.create("ana@x.com"),
            price=Price.restore(cents),
            now=NOW,
        )
        if status in ("confirmed", "refunded"):
            ticket.confirm()
        if entered:
            ticket.check_in(NOW)
        if status == "refunded":
            ticket.refund()
        elif status == "declined":
            ticket.decline()
        elif status == "cancelled":
            ticket.cancel()
        assert ticket.status == status
        self.tickets.save(ticket)

    def dashboard(self, event: Event) -> EventDashboard:
        data = GetEventDashboardInput(event.organizer_id.value, event.id.value)
        return GetEventDashboardUseCase(self.queries).execute(data)

    def cancel(self, event: Event) -> None:
        CancelEventUseCase(self.unit_of_work, self.events, self.tickets).execute(
            CancelEventInput(event.organizer_id.value, event.id.value)
        )


@pytest.fixture(params=["postgres", "fakes"])
def store(request: pytest.FixtureRequest, database: Engine) -> Store:
    if request.param == "postgres":
        return Store(
            SqlAlchemyUnitOfWork(database),
            EventSqlAlchemyRepository(database),
            TicketSqlAlchemyRepository(database),
            TicketSqlAlchemyQueries(database),
        )
    events, tickets = EventInMemoryRepository(), TicketInMemoryRepository()
    return Store(InMemoryUnitOfWork(), events, tickets, TicketInMemoryQueries(tickets, events))


@pytest.fixture
def new_event(store: Store, publish_event: PublishEvent) -> PublishEvent:
    """`publish_event`, gravado tambem nos fakes."""

    def new(capacity: int) -> Event:
        event = publish_event(capacity)
        store.events.save(event)
        return event

    return new


def test_event_without_sales_has_only_available_seats(
    store: Store, new_event: PublishEvent
) -> None:
    assert store.dashboard(new_event(5)) == EventDashboard(0, 0, 0, 5, 0, 0)


def test_each_status_counts_only_where_it_belongs(store: Store, new_event: PublishEvent) -> None:
    event, neighbor = new_event(20), new_event(7)
    # A receita soma o preco pago em cada compra, e nao o preco atual do evento.
    store.sell(event, "confirmed", cents=10_000, entered=True)
    store.sell(event, "confirmed", cents=10_000)
    store.sell(event, "confirmed", cents=15_050)
    for status, amount in {"pending": 4, "declined": 5, "cancelled": 6}.items():
        for _ in range(amount):
            store.sell(event, status, cents=777)
    store.sell(event, "refunded", cents=777, entered=True)
    store.sell(event, "refunded", cents=777)
    store.sell(neighbor, "confirmed", entered=True)
    store.sell(neighbor, "pending")

    assert store.dashboard(event) == EventDashboard(
        confirmed=3,
        pending=4,
        checked_in=1,
        available_seats=13,
        revenue_cents=35_050,
        refunded=2,
    )
    assert store.dashboard(neighbor) == EventDashboard(1, 1, 1, 5, 10_000, 0)


def test_cancellation_leaves_only_the_refunded(store: Store, new_event: PublishEvent) -> None:
    event, neighbor = new_event(5), new_event(5)
    store.sell(event, "confirmed", entered=True)
    store.sell(event, "confirmed")
    store.sell(event, "pending")
    store.sell(neighbor, "confirmed", entered=True)

    store.cancel(event)

    assert store.dashboard(event) == EventDashboard(0, 0, 0, 0, 0, 2)
    assert store.dashboard(neighbor) == EventDashboard(1, 0, 1, 4, 10_000, 0)


def test_foreign_missing_and_malformed_events_are_not_found(
    store: Store, new_event: PublishEvent
) -> None:
    event = new_event(5)
    dashboard = GetEventDashboardUseCase(store.queries)

    for actor, event_id in [
        (UserId.generate().value, event.id.value),
        (event.organizer_id.value, EventId.generate().value),
        (event.organizer_id.value, "abc"),
    ]:
        with pytest.raises(NotFoundError):
            dashboard.execute(GetEventDashboardInput(actor, event_id))
