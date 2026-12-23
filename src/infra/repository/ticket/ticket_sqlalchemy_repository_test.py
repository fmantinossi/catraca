"""Ingressos no Postgres: ida e volta, travas, restricoes e contagem de vagas."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine, select, text, update
from sqlalchemy.exc import IntegrityError, OperationalError

from domain._shared.pagination import PageInput
from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId
from domain.ticket.errors import TicketCodeTakenError
from domain.ticket.ticket_code_vo import TicketCode
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_id_vo import TicketId
from domain.ticket.ticket_status_vo import TicketStatus
from domain.user.user_entity import User
from infra.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from infra.persistence.ticket_tables import tickets
from infra.queries.event.event_sqlalchemy_queries import EventSqlAlchemyQueries
from infra.queries.ticket.ticket_sqlalchemy_queries import TicketSqlAlchemyQueries
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.ticket.ticket_in_memory_repository import TicketInMemoryRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from infra.repository.user.user_sqlalchemy_repository import UserSqlAlchemyRepository

NOW = datetime(2030, 1, 1, tzinfo=UTC)


class Rows:
    """Grava usuarios, eventos publicados e ingressos."""

    def __init__(self, database: Engine) -> None:
        self.users = UserSqlAlchemyRepository(database)
        self.events = EventSqlAlchemyRepository(database)
        self.tickets = TicketSqlAlchemyRepository(database)
        self.owner = self.user("dono@x.com")
        self.buyer = self.user("ana@x.com")
        self.event = self.new_event("Show")

    def user(self, email: str) -> User:
        user = User.create(name="A", email=email, password="segredo123", now=NOW)
        self.users.save(user)
        return user

    def new_event(self, name: str) -> Event:
        event = Event.create(
            organizer_id=self.owner.id,
            name=name,
            starts_at="2030-02-01T20:00",
            venue="Bar",
            capacity="10",
            price="100",
            now=NOW,
        )
        event.publish(NOW)
        self.events.save(event)
        return event

    def ticket(
        self,
        event: Event | None = None,
        status: TicketStatus = TicketStatus.PENDING,
        minutes: int = 0,
        partner: bool = False,
    ) -> Ticket:
        event = event or self.event
        ticket = Ticket.create(
            event_id=event.id,
            buyer_user_id=None if partner else self.buyer.id,
            buyer_email=self.buyer.email,
            price=event.price,
            now=NOW + timedelta(minutes=minutes),
        )
        if status is TicketStatus.CANCELLED:
            ticket.cancel()
        elif status is TicketStatus.DECLINED:
            ticket.decline()
        elif status is not TicketStatus.PENDING:
            ticket.confirm()
        if status is TicketStatus.REFUNDED:
            ticket.refund()
        self.tickets.save(ticket)
        return ticket


@pytest.fixture
def rows(database: Engine) -> Rows:
    return Rows(database)


def test_ticket_survives_the_round_trip_and_updates(rows: Rows) -> None:
    ticket = rows.ticket()
    ticket.confirm()
    ticket.check_in(NOW)
    rows.tickets.save(ticket)

    found = rows.tickets.find_by_id(ticket.id)

    assert found is not None
    assert (found.id, found.event_id, found.buyer_user_id, found.buyer_email, found.code) == (
        ticket.id,
        rows.event.id,
        rows.buyer.id,
        rows.buyer.email,
        ticket.code,
    )
    assert (found.status, found.price_paid, found.checked_in_at, found.created_at) == (
        TicketStatus.CONFIRMED,
        rows.event.price,
        NOW,
        NOW,
    )

    rows.tickets.delete(ticket.id)
    assert rows.tickets.find_by_id(ticket.id) is None


def test_ticket_sold_by_a_partner_has_no_account(rows: Rows) -> None:
    found = rows.tickets.find_by_id(rows.ticket(partner=True).id)

    assert found is not None
    assert found.buyer_user_id is None


def test_repeated_code_is_reported_so_that_another_can_be_drawn(rows: Rows) -> None:
    first = rows.ticket()
    second = Ticket.restore(
        ticket_id=TicketId.generate().value,
        event_id=rows.event.id.value,
        buyer_user_id=None,
        buyer_email="b@x.com",
        code=first.code.value,
        status="pending",
        price_paid_cents=1,
        checked_in_at=None,
        created_at=NOW,
    )

    with pytest.raises(TicketCodeTakenError):
        rows.tickets.save(second)


def test_locked_reads_find_the_ticket_and_hold_it(rows: Rows, database: Engine) -> None:
    ticket, other_event = rows.ticket(), rows.new_event("Outro")

    def is_locked() -> bool:
        with database.connect() as other:
            try:
                other.execute(select(tickets.c.id).with_for_update(nowait=True))
            except OperationalError:
                return True
            return False

    def by_id() -> bool:
        assert rows.tickets.find_by_id_for_update(ticket.id) is not None
        return is_locked()

    def by_code() -> bool:
        assert rows.tickets.find_by_code_for_update(rows.event.id, ticket.code) is not None
        return is_locked()

    unit_of_work = SqlAlchemyUnitOfWork(database)
    assert unit_of_work.run(by_id)
    assert unit_of_work.run(by_code)
    assert not is_locked()

    # Codigo de outro evento e codigo inexistente.
    assert rows.tickets.find_by_code_for_update(other_event.id, ticket.code) is None
    assert rows.tickets.find_by_code_for_update(rows.event.id, TicketCode.generate()) is None


def test_cancelling_the_event_applies_the_transitions_of_the_ticket(rows: Rows) -> None:
    fake = TicketInMemoryRepository()
    by_status = {status: rows.ticket(status=status) for status in TicketStatus}
    checked_in = rows.ticket(status=TicketStatus.CONFIRMED)
    checked_in.check_in(NOW)
    rows.tickets.save(checked_in)
    elsewhere = rows.ticket(rows.new_event("Outro"))
    everyone = [*by_status.values(), checked_in, elsewhere]
    for ticket in everyone:
        fake.save(ticket)

    rows.tickets.cancel_all_of_event(rows.event.id)
    fake.cancel_all_of_event(rows.event.id)

    def saved(ticket: Ticket) -> tuple[TicketStatus, datetime | None]:
        found = rows.tickets.find_by_id(ticket.id)
        assert found is not None
        return found.status, found.checked_in_at

    # O fake usa Ticket.cancel e Ticket.refund; o SQL precisa dar o mesmo resultado.
    assert [saved(t) for t in everyone] == [(t.status, t.checked_in_at) for t in everyone]
    assert {before: ticket.status for before, ticket in by_status.items()} == {
        TicketStatus.PENDING: TicketStatus.CANCELLED,
        TicketStatus.CONFIRMED: TicketStatus.REFUNDED,
        TicketStatus.DECLINED: TicketStatus.DECLINED,
        TicketStatus.CANCELLED: TicketStatus.CANCELLED,
        TicketStatus.REFUNDED: TicketStatus.REFUNDED,
    }
    assert saved(checked_in) == (TicketStatus.REFUNDED, NOW)
    assert saved(elsewhere) == (TicketStatus.PENDING, None)


@pytest.mark.parametrize(
    "invalid",
    [
        {"price_paid_cents": 0},
        {"status": "inventado"},
        {"event_id": "inexistente"},
        {"checked_in_at": NOW},
    ],
)
def test_database_refuses_invalid_values(
    rows: Rows, database: Engine, invalid: dict[str, object]
) -> None:
    rows.ticket()

    with pytest.raises(IntegrityError), database.begin() as connection:
        connection.execute(update(tickets).values(invalid))


def test_seats_are_counted_per_event_for_pending_and_confirmed(
    rows: Rows, database: Engine
) -> None:
    other = rows.new_event("Outro")
    empty = rows.new_event("Vazio")
    for status in TicketStatus:
        rows.ticket(status=status)
    rows.ticket(other)
    queries, event_queries = TicketSqlAlchemyQueries(database), EventSqlAlchemyQueries(database)

    listed = event_queries.list_on_sale(NOW, PageInput(page=1, page_size=10))

    assert [queries.count_occupied(e.id) for e in (rows.event, other, empty)] == [2, 1, 0]
    assert queries.count_occupied(EventId.generate()) == 0
    # A consulta agregada da vitrine nao multiplica eventos nem altera o total.
    assert {e.name: e.available_seats for e in listed.items} == {"Show": 8, "Outro": 9, "Vazio": 10}
    assert (len(listed.items), listed.total) == (3, 3)


def test_cancelled_event_has_no_seats_available(rows: Rows, database: Engine) -> None:
    with database.begin() as connection:
        connection.execute(text("UPDATE events SET status = 'cancelled'"))

    view = EventSqlAlchemyQueries(database).detail_for_organizer(rows.event.id, rows.owner.id)

    assert view is not None
    assert view.available_seats == 0


def test_buyer_lists_only_their_own_tickets_newest_first(rows: Rows, database: Engine) -> None:
    created = [rows.ticket(minutes=minutes) for minutes in range(3)]
    rows.ticket(partner=True)
    stranger = rows.user("bia@x.com")
    queries = TicketSqlAlchemyQueries(database)

    first = queries.list_by_buyer(rows.buyer.id, PageInput(page=1, page_size=2))
    second = queries.list_by_buyer(rows.buyer.id, PageInput(page=2, page_size=2))

    assert [t.id for t in first.items + second.items] == [t.id.value for t in reversed(created)]
    assert (first.total, first.has_next, second.has_next) == (3, True, False)
    newest = first.items[0]
    assert (newest.code, newest.status, newest.price_paid_cents) == (
        created[2].code.value,
        TicketStatus.PENDING,
        10_000,
    )
    assert (newest.event_name, newest.event_starts_at, newest.event_venue) == (
        "Show",
        rows.event.starts_at.value,
        "Bar",
    )
    assert queries.list_by_buyer(stranger.id, PageInput(page=1, page_size=2)).items == []
