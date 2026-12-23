"""Check-in: situacoes de R10 com fakes e, no Postgres, leituras simultaneas."""

from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Barrier

import pytest
from sqlalchemy import Engine

from domain._shared.errors import NotFoundError
from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId
from domain.event.event_status_vo import EventStatus
from domain.event.price_vo import Price
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_status_vo import TicketStatus
from domain.user.email_vo import Email
from domain.user.user_id_vo import UserId
from infra.persistence.in_memory_unit_of_work import InMemoryUnitOfWork
from infra.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from infra.repository.event.event_in_memory_repository import EventInMemoryRepository
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.ticket.ticket_in_memory_repository import TicketInMemoryRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from usecase.ticket.check_in_ticket_dto import CheckInResult, CheckInTicketInput
from usecase.ticket.check_in_ticket_usecase import CheckInTicketUseCase

NOW = datetime(2030, 1, 1, tzinfo=UTC)
EARLIER = datetime(2029, 12, 31, tzinfo=UTC)
READS = 20


def _ticket(
    event_id: EventId,
    status: TicketStatus = TicketStatus.CONFIRMED,
    checked_in_at: datetime | None = None,
) -> Ticket:
    new = Ticket.create(
        event_id=event_id,
        buyer_user_id=None,
        buyer_email=Email.create("ana@x.com"),
        price=Price.create("100"),
        now=EARLIER,
    )
    return Ticket.restore(
        ticket_id=new.id.value,
        event_id=event_id.value,
        buyer_user_id=None,
        buyer_email=new.buyer_email.value,
        code=new.code.value,
        status=status.value,
        price_paid_cents=new.price_paid.cents,
        checked_in_at=checked_in_at,
        created_at=EARLIER,
    )


class Scenario:
    def __init__(self) -> None:
        self.owner = UserId.generate()
        self._events = EventInMemoryRepository()
        self._tickets = TicketInMemoryRepository()

    def event(self, status: EventStatus = EventStatus.PUBLISHED) -> EventId:
        """Evento que comecou antes de NOW: e quando o check-in acontece."""
        event = Event.restore(
            event_id=EventId.generate().value,
            organizer_id=self.owner.value,
            name="Show",
            starts_at=EARLIER,
            venue="Bar",
            capacity=5,
            price_cents=10_000,
            status=status.value,
            created_at=EARLIER,
        )
        self._events.save(event)
        return event.id

    def ticket(
        self,
        event_id: EventId,
        status: TicketStatus = TicketStatus.CONFIRMED,
        checked_in_at: datetime | None = None,
    ) -> Ticket:
        ticket = _ticket(event_id, status, checked_in_at)
        self._tickets.save(ticket)
        return ticket

    def check_in(self, event_id: str, code: str, actor: UserId | None = None) -> CheckInResult:
        return CheckInTicketUseCase(
            InMemoryUnitOfWork(), self._events, self._tickets, lambda: NOW
        ).execute(CheckInTicketInput((actor or self.owner).value, event_id, code))


def test_confirmed_ticket_enters_once_however_the_code_is_typed() -> None:
    scenario = Scenario()
    event_id = scenario.event()
    ticket = scenario.ticket(event_id)

    first = scenario.check_in(event_id.value, f"  {ticket.code.value.lower()} ")

    assert (first, ticket.checked_in_at) == (CheckInResult.ADMITTED, NOW)
    for typed in (ticket.code.value, ticket.code.value.lower(), f" {ticket.code.value}\t"):
        assert scenario.check_in(event_id.value, typed) is CheckInResult.ALREADY_USED


@pytest.mark.parametrize("status", [s for s in TicketStatus if s is not TicketStatus.CONFIRMED])
@pytest.mark.parametrize("checked_in_at", [None, EARLIER])
def test_not_confirmed_comes_before_already_used(
    status: TicketStatus, checked_in_at: datetime | None
) -> None:
    scenario = Scenario()
    event_id = scenario.event()
    ticket = scenario.ticket(event_id, status, checked_in_at)

    assert scenario.check_in(event_id.value, ticket.code.value) is CheckInResult.NOT_CONFIRMED
    assert ticket.checked_in_at == checked_in_at


@pytest.mark.parametrize("status", TicketStatus)
@pytest.mark.parametrize("checked_in_at", [None, EARLIER])
def test_cancelled_event_comes_before_the_state_of_the_ticket(
    status: TicketStatus, checked_in_at: datetime | None
) -> None:
    scenario = Scenario()
    event_id = scenario.event(EventStatus.CANCELLED)
    ticket = scenario.ticket(event_id, status, checked_in_at)

    assert scenario.check_in(event_id.value, ticket.code.value) is CheckInResult.EVENT_CANCELLED
    assert ticket.checked_in_at == checked_in_at


@pytest.mark.parametrize("event_status", EventStatus)
def test_invalid_code_comes_before_everything(event_status: EventStatus) -> None:
    scenario = Scenario()
    event_id = scenario.event(event_status)
    foreign = [
        scenario.ticket(scenario.event()),
        scenario.ticket(scenario.event(), TicketStatus.DECLINED),
        scenario.ticket(scenario.event(EventStatus.CANCELLED), checked_in_at=EARLIER),
    ]

    codes = [*(ticket.code.value for ticket in foreign), "ZZZZZZZZ", "", "   ", "ABC", "A" * 500]
    for code in codes:
        assert scenario.check_in(event_id.value, code) is CheckInResult.INVALID_CODE
    assert [ticket.checked_in_at for ticket in foreign] == [None, None, EARLIER]


@pytest.mark.parametrize("event_status", EventStatus)
def test_only_the_owner_gets_an_answer(event_status: EventStatus) -> None:
    scenario = Scenario()
    event_id = scenario.event(event_status)
    ticket = scenario.ticket(event_id)

    for code in (ticket.code.value, "ZZZZZZZZ", ""):
        with pytest.raises(NotFoundError):
            scenario.check_in(event_id.value, code, actor=UserId.generate())
        with pytest.raises(NotFoundError):
            scenario.check_in(EventId.generate().value, code)
        with pytest.raises(NotFoundError):
            scenario.check_in("abc", code)
    assert ticket.checked_in_at is None


def test_reads_at_once_admit_exactly_one(
    database: Engine, publish_event: Callable[[int], Event]
) -> None:
    tickets = TicketSqlAlchemyRepository(database)
    use_case = CheckInTicketUseCase(
        SqlAlchemyUnitOfWork(database),
        EventSqlAlchemyRepository(database),
        tickets,
        lambda: datetime.now(UTC),
    )
    event = publish_event(5)
    barrier = Barrier(READS)

    def read(code: str) -> CheckInResult:
        barrier.wait()
        return use_case.execute(CheckInTicketInput(event.organizer_id.value, event.id.value, code))

    for _ in range(5):
        ticket = _ticket(event.id)
        tickets.save(ticket)
        with ThreadPoolExecutor(READS) as pool:
            results = Counter(pool.map(read, [ticket.code.value] * READS))

        assert results == {CheckInResult.ADMITTED: 1, CheckInResult.ALREADY_USED: READS - 1}
        stored = tickets.find_by_id(ticket.id)
        assert stored is not None
        assert stored.checked_in_at is not None
