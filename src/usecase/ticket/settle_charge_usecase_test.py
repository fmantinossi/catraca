"""Resposta do gateway: regras com fakes e, no Postgres, a corrida com novas compras."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from functools import partial
from threading import Barrier

import pytest
from sqlalchemy import Engine

from domain.event.errors import SoldOutError
from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId
from domain.event.price_vo import Price
from domain.payment.charge_entity import Charge
from domain.payment.charge_id_vo import ChargeId
from domain.payment.charge_outcome_vo import ChargeOutcome
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_status_vo import TicketStatus
from domain.user.email_vo import Email
from infra.gateway.simulated_payment_gateway import SimulatedPaymentGateway
from infra.persistence.in_memory_unit_of_work import InMemoryUnitOfWork
from infra.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from infra.queries.ticket.ticket_sqlalchemy_queries import TicketSqlAlchemyQueries
from infra.repository.event.event_in_memory_repository import EventInMemoryRepository
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.payment.charge_in_memory_repository import ChargeInMemoryRepository
from infra.repository.payment.charge_sqlalchemy_repository import ChargeSqlAlchemyRepository
from infra.repository.ticket.ticket_in_memory_repository import TicketInMemoryRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from usecase.ticket.purchase_ticket_dto import PurchaseTicketInput
from usecase.ticket.purchase_ticket_usecase import PurchaseTicketUseCase
from usecase.ticket.settle_charge_dto import SettleChargeInput
from usecase.ticket.settle_charge_usecase import SettleChargeUseCase

NOW = datetime(2030, 1, 1, tzinfo=UTC)


class Scenario:
    def __init__(self, outcome: ChargeOutcome) -> None:
        self.tickets = TicketInMemoryRepository()
        self.charges = ChargeInMemoryRepository()
        self.ticket = Ticket.create(
            event_id=EventId.generate(),
            buyer_user_id=None,
            buyer_email=Email.create("ana@x.com"),
            price=Price.create("100"),
            now=NOW,
        )
        self.charge = Charge.create(ticket_id=self.ticket.id, outcome=outcome, due_at=NOW)
        self.tickets.save(self.ticket)
        self.charges.save(self.charge)

    def settle(self, charge_id: str | None = None) -> None:
        SettleChargeUseCase(
            InMemoryUnitOfWork(),
            EventInMemoryRepository(),
            self.tickets,
            self.charges,
            lambda: NOW,
        ).execute(SettleChargeInput(charge_id or self.charge.id.value))


@pytest.mark.parametrize(
    ("outcome", "status"),
    [
        (ChargeOutcome.APPROVED, TicketStatus.CONFIRMED),
        (ChargeOutcome.DECLINED, TicketStatus.DECLINED),
    ],
)
def test_answer_decides_the_status_once(outcome: ChargeOutcome, status: TicketStatus) -> None:
    scenario = Scenario(outcome)

    for _ in range(2):
        scenario.settle()
        assert scenario.ticket.status is status
        assert scenario.charge.settled_at == NOW


@pytest.mark.parametrize("outcome", ChargeOutcome)
def test_late_answer_does_not_change_a_cancelled_ticket(outcome: ChargeOutcome) -> None:
    scenario = Scenario(outcome)
    scenario.ticket.cancel()

    scenario.settle()

    assert scenario.ticket.status is TicketStatus.CANCELLED
    assert scenario.charge.settled_at == NOW


def test_unknown_charge_is_ignored() -> None:
    scenario = Scenario(ChargeOutcome.APPROVED)

    scenario.settle(ChargeId.generate().value)

    assert scenario.ticket.status is TicketStatus.PENDING


@pytest.mark.parametrize("last_four", ["0001", "0002"])
def test_answers_and_purchases_at_once_respect_the_capacity(
    database: Engine, publish_event: Callable[[int], Event], last_four: str
) -> None:
    unit_of_work = SqlAlchemyUnitOfWork(database)
    events = EventSqlAlchemyRepository(database)
    tickets = TicketSqlAlchemyRepository(database)
    charges = ChargeSqlAlchemyRepository(database)
    queries = TicketSqlAlchemyQueries(database)
    clock = partial(datetime.now, UTC)
    purchase = PurchaseTicketUseCase(
        unit_of_work, events, tickets, queries, charges, SimulatedPaymentGateway(0), clock
    )
    settle = SettleChargeUseCase(unit_of_work, events, tickets, charges, clock)
    barrier = Barrier(15)

    def at_once(action: Callable[[], object]) -> str:
        barrier.wait()
        try:
            action()
        except SoldOutError:
            return "sold_out"
        return "ok"

    for _ in range(5):
        event = publish_event(5)
        data = PurchaseTicketInput(event.id.value, f"400000000000{last_four}", "ana@x.com")
        for _ in range(5):
            purchase.execute(data)
        due = charges.list_due_ids(clock())
        assert len(due) == 5

        actions: list[Callable[[], object]] = [
            *(partial(settle.execute, SettleChargeInput(charge.value)) for charge in due),
            *[partial(purchase.execute, data)] * 10,
        ]
        with ThreadPoolExecutor(len(actions)) as pool:
            results = list(pool.map(at_once, actions))

        assert results[:5] == ["ok"] * 5
        # Aprovados seguem ocupando; cada recusa libera no maximo uma vaga.
        accepted = results[5:].count("ok")
        assert accepted == 0 if last_four == "0001" else accepted <= 5
        occupied = queries.count_occupied(event.id)
        assert occupied == (5 if last_four == "0001" else accepted)
        for charge in charges.list_due_ids(clock()):
            settle.execute(SettleChargeInput(charge.value))
