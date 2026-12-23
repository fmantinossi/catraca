"""Compra: regras com fakes e, no Postgres, a lotacao sob concorrencia."""

from collections import Counter
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from functools import partial
from threading import Barrier

import pytest
from sqlalchemy import Engine

from domain._shared.errors import NotFoundError
from domain.event.errors import CapacityBelowOccupiedError, EventNotAvailableError, SoldOutError
from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId
from domain.payment.card_number_vo import CardNumber
from domain.payment.charge_entity import Charge
from domain.payment.charge_outcome_vo import ChargeOutcome
from domain.payment.errors import InvalidCardNumberError
from domain.ticket.errors import TicketCodeTakenError
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_id_vo import TicketId
from domain.ticket.ticket_status_vo import TicketStatus
from domain.user.errors import InvalidEmailError
from domain.user.user_id_vo import UserId
from infra.persistence.in_memory_unit_of_work import InMemoryUnitOfWork
from infra.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from infra.queries.ticket.ticket_in_memory_queries import TicketInMemoryQueries
from infra.queries.ticket.ticket_sqlalchemy_queries import TicketSqlAlchemyQueries
from infra.repository.event.event_in_memory_repository import EventInMemoryRepository
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.payment.charge_in_memory_repository import ChargeInMemoryRepository
from infra.repository.payment.charge_sqlalchemy_repository import ChargeSqlAlchemyRepository
from infra.repository.ticket.ticket_in_memory_repository import TicketInMemoryRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from usecase.event.edit_event_dto import EditEventInput
from usecase.event.edit_event_usecase import EditEventUseCase
from usecase.ticket.purchase_ticket_dto import PurchaseTicketInput
from usecase.ticket.purchase_ticket_usecase import PurchaseTicketUseCase

NOW = datetime(2030, 1, 1, tzinfo=UTC)
CARD = "4000000000000001"
BUYERS = 30


class ApprovingGateway:
    def request_charge(self, ticket_id: TicketId, card: CardNumber, now: datetime) -> Charge:
        return Charge.create(ticket_id=ticket_id, outcome=ChargeOutcome.APPROVED, due_at=now)


class CollidingRepository(TicketInMemoryRepository):
    """Recusa os primeiros codigos, como se ja existissem."""

    def __init__(self, collisions: int) -> None:
        super().__init__()
        self.collisions = collisions

    def save(self, ticket: Ticket) -> None:
        if self.collisions > 0:
            self.collisions -= 1
            raise TicketCodeTakenError
        super().save(ticket)


class Scenario:
    def __init__(self, tickets: TicketInMemoryRepository | None = None) -> None:
        self.now = NOW
        self.events = EventInMemoryRepository()
        self.tickets = tickets or TicketInMemoryRepository()
        self.charges = ChargeInMemoryRepository()
        self.purchase = PurchaseTicketUseCase(
            InMemoryUnitOfWork(),
            self.events,
            self.tickets,
            TicketInMemoryQueries(self.tickets, self.events),
            self.charges,
            ApprovingGateway(),
            lambda: self.now,
        )

    def event(self, *, capacity: str = "1", published: bool = True) -> Event:
        event = Event.create(
            organizer_id=UserId.generate(),
            name="Show",
            starts_at="2030-02-01T20:00",
            venue="Bar",
            capacity=capacity,
            price="100",
            now=NOW,
        )
        if published:
            event.publish(NOW)
        self.events.save(event)
        return event


def test_ticket_is_born_pending_at_the_current_price_with_a_charge() -> None:
    scenario = Scenario()
    event, buyer = scenario.event(), UserId.generate()

    output = scenario.purchase.execute(
        PurchaseTicketInput(event.id.value, CARD, "Ana@X.com", buyer.value)
    )

    [ticket] = scenario.tickets.tickets.values()
    [charge] = scenario.charges.charges.values()
    assert (output.ticket_id, output.code) == (ticket.id.value, ticket.code.value)
    assert (ticket.status, ticket.price_paid, ticket.created_at) == (
        TicketStatus.PENDING,
        event.price,
        NOW,
    )
    assert (ticket.buyer_user_id, ticket.buyer_email.value) == (buyer, "ana@x.com")
    assert (charge.ticket_id, charge.settled_at) == (ticket.id, None)


def test_partner_buys_with_an_email_and_no_account() -> None:
    scenario = Scenario()

    scenario.purchase.execute(PurchaseTicketInput(scenario.event().id.value, CARD, "ana@x.com"))

    [ticket] = scenario.tickets.tickets.values()
    assert ticket.buyer_user_id is None


def test_refusals_are_distinct_ordered_and_create_nothing() -> None:
    scenario = Scenario()
    draft = scenario.event(published=False).id.value
    on_sale = scenario.event().id.value
    missing = EventId.generate().value

    for event_id, card, email, error in [
        # Cartao e e-mail vem antes do evento.
        (missing, "123", "ana@x.com", InvalidCardNumberError),
        (missing, CARD, "ana", InvalidEmailError),
        (missing, CARD, "ana@x.com", EventNotAvailableError),
        (draft, CARD, "ana@x.com", EventNotAvailableError),
        ("abc", CARD, "ana@x.com", NotFoundError),
    ]:
        with pytest.raises(error):
            scenario.purchase.execute(PurchaseTicketInput(event_id, card, email))
    assert not scenario.tickets.tickets

    scenario.purchase.execute(PurchaseTicketInput(on_sale, CARD, "ana@x.com"))
    with pytest.raises(SoldOutError):
        scenario.purchase.execute(PurchaseTicketInput(on_sale, CARD, "ana@x.com"))
    assert len(scenario.tickets.tickets) == len(scenario.charges.charges) == 1


def test_sales_stop_at_the_very_start_of_the_event() -> None:
    scenario = Scenario()
    event = scenario.event(capacity="5")
    data = PurchaseTicketInput(event.id.value, CARD, "ana@x.com")
    scenario.now = event.starts_at.value - timedelta(microseconds=1)
    scenario.purchase.execute(data)

    scenario.now = event.starts_at.value
    with pytest.raises(EventNotAvailableError):
        scenario.purchase.execute(data)
    assert len(scenario.tickets.tickets) == 1


def test_repeated_code_is_drawn_again_a_limited_number_of_times() -> None:
    scenario = Scenario(CollidingRepository(collisions=4))
    data = PurchaseTicketInput(scenario.event().id.value, CARD, "ana@x.com")
    scenario.purchase.execute(data)
    assert len(scenario.tickets.tickets) == 1

    scenario = Scenario(CollidingRepository(collisions=5))
    data = PurchaseTicketInput(scenario.event().id.value, CARD, "ana@x.com")
    with pytest.raises(TicketCodeTakenError):
        scenario.purchase.execute(data)


def test_card_number_does_not_appear_in_the_input_repr() -> None:
    assert CARD not in repr(PurchaseTicketInput("e", CARD, "ana@x.com"))


# Concorrencia, no Postgres: cada thread usa a propria conexao


def _purchase(database: Engine) -> PurchaseTicketUseCase:
    return PurchaseTicketUseCase(
        SqlAlchemyUnitOfWork(database),
        EventSqlAlchemyRepository(database),
        TicketSqlAlchemyRepository(database),
        TicketSqlAlchemyQueries(database),
        ChargeSqlAlchemyRepository(database),
        ApprovingGateway(),
        lambda: datetime.now(UTC),
    )


def _at_once(actions: Sequence[Callable[[], object]]) -> Counter[str]:
    """Executa tudo ao mesmo tempo e conta os resultados: "ok" ou o nome do erro."""
    barrier = Barrier(len(actions))

    def run(action: Callable[[], object]) -> str:
        barrier.wait()
        try:
            action()
        except Exception as error:
            return type(error).__name__
        return "ok"

    with ThreadPoolExecutor(len(actions)) as pool:
        return Counter(pool.map(run, actions))


def test_simultaneous_purchases_never_exceed_the_capacity(
    database: Engine, publish_event: Callable[[int], Event]
) -> None:
    purchase, queries = _purchase(database), TicketSqlAlchemyQueries(database)
    rounds = []

    for _ in range(10):
        event = publish_event(5)
        data = PurchaseTicketInput(event.id.value, CARD, "ana@x.com")
        results = _at_once([partial(purchase.execute, data)] * BUYERS)
        rounds.append((results["ok"], results["SoldOutError"], queries.count_occupied(event.id)))

    assert rounds == [(5, 25, 5)] * 10


def test_capacity_reduction_and_purchases_at_once_respect_the_capacity(
    database: Engine, publish_event: Callable[[int], Event]
) -> None:
    purchase, queries = _purchase(database), TicketSqlAlchemyQueries(database)
    events = EventSqlAlchemyRepository(database)
    edit = EditEventUseCase(
        SqlAlchemyUnitOfWork(database), events, queries, lambda: datetime.now(UTC)
    )

    for _ in range(10):
        event = publish_event(10)
        event_id = event.id.value
        data = PurchaseTicketInput(event_id, CARD, "ana@x.com")
        reduction = EditEventInput(
            event.organizer_id.value, event_id, "Show", "2090-02-01T20:00", "Bar", "3", "100"
        )
        actions: list[Callable[[], object]] = [partial(purchase.execute, data)] * 10
        results = _at_once([*actions, partial(edit.execute, reduction)])

        saved = events.find_by_id(event.id)
        assert saved is not None
        assert queries.count_occupied(event.id) <= saved.capacity.value
        assert set(results) <= {"ok", SoldOutError.__name__, CapacityBelowOccupiedError.__name__}
