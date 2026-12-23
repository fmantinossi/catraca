"""Cancelamento: posse com fakes e, no Postgres, as corridas com compra, gateway e outro igual."""

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from functools import partial
from threading import Barrier
from threading import Event as Signal

import pytest
from sqlalchemy import Engine, text

from domain._shared.errors import NotFoundError
from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId
from domain.event.event_status_vo import EventStatus
from domain.user.user_id_vo import UserId
from infra.gateway.simulated_payment_gateway import SimulatedPaymentGateway
from infra.persistence.in_memory_unit_of_work import InMemoryUnitOfWork
from infra.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from infra.queries.ticket.ticket_sqlalchemy_queries import TicketSqlAlchemyQueries
from infra.repository.event.event_in_memory_repository import EventInMemoryRepository
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.payment.charge_sqlalchemy_repository import ChargeSqlAlchemyRepository
from infra.repository.ticket.ticket_in_memory_repository import TicketInMemoryRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from usecase.event.cancel_event_dto import CancelEventInput
from usecase.event.cancel_event_usecase import CancelEventUseCase
from usecase.ticket.purchase_ticket_dto import PurchaseTicketInput
from usecase.ticket.purchase_ticket_usecase import PurchaseTicketUseCase
from usecase.ticket.settle_charge_dto import SettleChargeInput
from usecase.ticket.settle_charge_usecase import SettleChargeUseCase

NOW = datetime(2030, 1, 1, tzinfo=UTC)
ROUNDS = 10
APPROVED, DECLINED = "4000000000000001", "4000000000000002"


def test_foreign_missing_and_malformed_events_are_not_found() -> None:
    events = EventInMemoryRepository()
    # Rascunho: o 404 vem antes do 409, que revelaria que o evento existe.
    draft = Event.create(
        organizer_id=UserId.generate(),
        name="Show",
        starts_at="2030-02-01T20:00",
        venue="Bar",
        capacity="1",
        price="100",
        now=NOW,
    )
    events.save(draft)
    cancel = CancelEventUseCase(InMemoryUnitOfWork(), events, TicketInMemoryRepository())

    for actor, event_id in [
        (UserId.generate().value, draft.id.value),
        (draft.organizer_id.value, EventId.generate().value),
        (draft.organizer_id.value, "abc"),
    ]:
        with pytest.raises(NotFoundError):
            cancel.execute(CancelEventInput(actor, event_id))
    assert draft.status is EventStatus.DRAFT


# Concorrencia, no Postgres: cada thread usa a propria conexao


class Store:
    """Os casos de uso sobre o mesmo banco. O gateway responde na hora em que e consultado."""

    def __init__(self, database: Engine) -> None:
        unit_of_work = SqlAlchemyUnitOfWork(database)
        self._database = database
        self._clock = partial(datetime.now, UTC)
        self.events = EventSqlAlchemyRepository(database)
        self._tickets = TicketSqlAlchemyRepository(database)
        self._charges = ChargeSqlAlchemyRepository(database)
        self._purchase = PurchaseTicketUseCase(
            unit_of_work,
            self.events,
            self._tickets,
            TicketSqlAlchemyQueries(database),
            self._charges,
            SimulatedPaymentGateway(0),
            self._clock,
        )
        self._settle = SettleChargeUseCase(
            unit_of_work, self.events, self._tickets, self._charges, self._clock
        )
        self._cancel = CancelEventUseCase(unit_of_work, self.events, self._tickets)

    def purchase(self, event: Event, card: str) -> Callable[[], object]:
        data = PurchaseTicketInput(event.id.value, card, "ana@x.com")
        return partial(self._purchase.execute, data)

    def cancel(self, event: Event) -> Callable[[], object]:
        data = CancelEventInput(event.organizer_id.value, event.id.value)
        return partial(self._cancel.execute, data)

    def due_answers(self) -> list[Callable[[], object]]:
        return [
            partial(self._settle.execute, SettleChargeInput(charge_id.value))
            for charge_id in self._charges.list_due_ids(self._clock())
        ]

    def outcomes(self, event: Event) -> list[tuple[str, str]]:
        """(resposta do gateway, status) de cada ingresso do evento."""
        statement = text(
            "SELECT c.outcome, t.status FROM tickets t JOIN charges c ON c.ticket_id = t.id"
            " WHERE t.event_id = :event_id ORDER BY t.id"
        )
        with self._database.connect() as connection:
            rows = connection.execute(statement, {"event_id": event.id.value})
            return [(outcome, status) for outcome, status in rows]


def _result(action: Callable[[], object]) -> str:
    try:
        action()
    except Exception as error:
        return type(error).__name__
    return "ok"


def _cancel_amid(
    cancel: Callable[[], object], actions: Sequence[Callable[[], object]]
) -> tuple[str, list[str]]:
    """Dispara `actions` juntas e cancela assim que a primeira terminar, com as outras em curso."""
    barrier, first_done = Barrier(len(actions)), Signal()

    def run(action: Callable[[], object]) -> str:
        barrier.wait()
        result = _result(action)
        first_done.set()
        return result

    def run_cancel() -> str:
        first_done.wait()
        return _result(cancel)

    with ThreadPoolExecutor(len(actions) + 1) as pool:
        cancelled = pool.submit(run_cancel)
        results = list(pool.map(run, actions))
        return cancelled.result(), results


def test_no_purchase_escapes_the_cancellation(
    database: Engine, publish_event: Callable[[int], Event]
) -> None:
    store = Store(database)

    for _ in range(ROUNDS):
        event = publish_event(50)
        purchases = [store.purchase(event, card) for card in [APPROVED, DECLINED] * 15]

        cancelled, results = _cancel_amid(store.cancel(event), purchases)

        assert cancelled == "ok"
        assert set(results) <= {"ok", "EventNotAvailableError"}
        before = store.outcomes(event)
        assert len(before) == results.count("ok") >= 1
        assert {status for _, status in before} == {"cancelled"}

        # As respostas do gateway chegam todas depois do cancelamento e nao mudam nada.
        answers = store.due_answers()
        assert len(answers) == len(before)
        assert [_result(answer) for answer in answers] == ["ok"] * len(before)
        assert store.outcomes(event) == before
        assert store.due_answers() == []


def test_answers_during_the_cancellation_leave_no_active_ticket(
    database: Engine, publish_event: Callable[[int], Event]
) -> None:
    store = Store(database)

    for _ in range(ROUNDS):
        event = publish_event(50)
        for card in [APPROVED, DECLINED] * 10:
            store.purchase(event, card)()
        answers = store.due_answers()
        assert len(answers) == 20

        cancelled, results = _cancel_amid(store.cancel(event), answers)

        assert (cancelled, results) == ("ok", ["ok"] * 20)
        # Respondido antes: estornado ou recusado. Respondido depois: cancelado.
        assert set(store.outcomes(event)) <= {
            ("approved", "refunded"),
            ("approved", "cancelled"),
            ("declined", "declined"),
            ("declined", "cancelled"),
        }
        assert store.due_answers() == []


def test_only_one_of_the_simultaneous_cancellations_is_accepted(
    database: Engine, publish_event: Callable[[int], Event]
) -> None:
    store = Store(database)

    for _ in range(ROUNDS):
        event = publish_event(5)
        store.purchase(event, APPROVED)()
        barrier = Barrier(2)

        def run(cancel: Callable[[], object], barrier: Barrier = barrier) -> str:
            barrier.wait()
            return _result(cancel)

        with ThreadPoolExecutor(2) as pool:
            results = sorted(pool.map(run, [store.cancel(event)] * 2))

        assert results == ["EventCancelledError", "ok"]
        saved = store.events.find_by_id(event.id)
        assert saved is not None
        assert saved.status is EventStatus.CANCELLED
        assert store.outcomes(event) == [("approved", "cancelled")]
