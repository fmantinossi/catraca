"""Laco do worker; com o banco real, a retomada do que ficou pendente."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Event as StopSignal
from threading import Thread
from time import monotonic, sleep

import pytest
from sqlalchemy import Engine

from config.env import Config
from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId
from domain.event.price_vo import Price
from domain.payment.charge_entity import Charge
from domain.payment.charge_id_vo import ChargeId
from domain.payment.charge_outcome_vo import ChargeOutcome
from domain.payment.charge_repository import ChargeRepository
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_repository import TicketRepository
from domain.ticket.ticket_status_vo import TicketStatus
from domain.user.email_vo import Email
from infra.persistence.in_memory_unit_of_work import InMemoryUnitOfWork
from infra.repository.event.event_in_memory_repository import EventInMemoryRepository
from infra.repository.payment.charge_in_memory_repository import ChargeInMemoryRepository
from infra.repository.payment.charge_sqlalchemy_repository import ChargeSqlAlchemyRepository
from infra.repository.ticket.ticket_in_memory_repository import TicketInMemoryRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from usecase.ticket.settle_charge_usecase import SettleChargeUseCase
from worker import ChargeWorker, build_worker


def _now() -> datetime:
    return datetime.now(UTC)


def _wait_until(condition: Callable[[], bool]) -> None:
    deadline = monotonic() + 10
    while not condition():
        assert monotonic() < deadline, "a condicao nao foi atingida a tempo"
        sleep(0.02)


class RunningWorker:
    """Executa o worker em outra thread e, na saida, o para como o SIGTERM faz."""

    def __init__(self, worker: ChargeWorker) -> None:
        self._stop = StopSignal()
        self._thread = Thread(target=worker.run, args=(self._stop,), daemon=True)

    def __enter__(self) -> None:
        self._thread.start()

    def __exit__(self, *_: object) -> None:
        self._stop.set()
        self._thread.join(5)
        assert not self._thread.is_alive()


class FaultyChargeRepository(ChargeInMemoryRepository):
    """A primeira busca falha, como com o banco fora do ar, e `broken` falha sempre."""

    def __init__(self) -> None:
        super().__init__()
        self.outages = 1
        self.broken: ChargeId | None = None

    def list_due_ids(self, now: datetime) -> list[ChargeId]:
        if self.outages:
            self.outages -= 1
            raise ConnectionError("banco fora do ar")
        return super().list_due_ids(now)

    def find_by_id(self, charge_id: ChargeId) -> Charge | None:
        if charge_id == self.broken:
            raise RuntimeError("cobranca com defeito")
        return super().find_by_id(charge_id)


def _sell(
    tickets: TicketRepository, charges: ChargeRepository, event_id: EventId, due_in: float
) -> tuple[Ticket, Charge]:
    ticket = Ticket.create(
        event_id=event_id,
        buyer_user_id=None,
        buyer_email=Email.create("ana@x.com"),
        price=Price.create("100"),
        now=_now(),
    )
    charge = Charge.create(
        ticket_id=ticket.id,
        outcome=ChargeOutcome.APPROVED,
        due_at=_now() + timedelta(seconds=due_in),
    )
    tickets.save(ticket)
    charges.save(charge)
    return ticket, charge


def test_neither_an_outage_nor_a_broken_charge_stops_the_others(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    charges, tickets = FaultyChargeRepository(), TicketInMemoryRepository()
    settle = SettleChargeUseCase(
        InMemoryUnitOfWork(), EventInMemoryRepository(), tickets, charges, _now
    )
    # A cobranca com defeito e a mais antiga: vem sempre na frente das outras.
    broken_ticket, broken = _sell(tickets, charges, EventId.generate(), due_in=-10)
    others = [_sell(tickets, charges, EventId.generate(), due_in=-1)[0] for _ in range(3)]
    charges.broken = broken.id
    heartbeat = tmp_path / "heartbeat"

    with RunningWorker(ChargeWorker(charges, settle, _now, heartbeat)):
        _wait_until(lambda: all(t.status is TicketStatus.CONFIRMED for t in others))

    assert broken_ticket.status is TicketStatus.PENDING
    assert heartbeat.exists()
    assert "banco fora do ar" in caplog.text
    assert broken.id.value in caplog.text


def test_restarted_worker_resumes_from_the_database(
    config: Config,
    database: Engine,
    publish_event: Callable[[int], Event],
    tmp_path: Path,
) -> None:
    tickets, charges = TicketSqlAlchemyRepository(database), ChargeSqlAlchemyRepository(database)
    event_id = publish_event(5).id

    def confirmed(ticket: Ticket) -> bool:
        found = tickets.find_by_id(ticket.id)
        return found is not None and found.status is TicketStatus.CONFIRMED

    first, _ = _sell(tickets, charges, event_id, due_in=0)
    second, _ = _sell(tickets, charges, event_id, due_in=1)
    with RunningWorker(build_worker(config, tmp_path / "heartbeat")):
        _wait_until(lambda: confirmed(first))
        assert not confirmed(second)

    with RunningWorker(build_worker(config, tmp_path / "heartbeat")):
        _wait_until(lambda: confirmed(second))
    assert charges.list_due_ids(_now()) == []
