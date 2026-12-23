from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError

from domain.event.event_entity import Event
from domain.payment.charge_entity import Charge
from domain.payment.charge_outcome_vo import ChargeOutcome
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_id_vo import TicketId
from domain.user.user_entity import User
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.payment.charge_sqlalchemy_repository import ChargeSqlAlchemyRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from infra.repository.user.user_sqlalchemy_repository import UserSqlAlchemyRepository

NOW = datetime(2030, 1, 1, tzinfo=UTC)


@pytest.fixture
def ticket_ids(database: Engine) -> list[TicketId]:
    owner = User.create(name="A", email="a@x.com", password="segredo123", now=NOW)
    UserSqlAlchemyRepository(database).save(owner)
    event = Event.create(
        organizer_id=owner.id,
        name="Show",
        starts_at="2030-02-01T20:00",
        venue="Bar",
        capacity="9",
        price="100",
        now=NOW,
    )
    EventSqlAlchemyRepository(database).save(event)
    created = [
        Ticket.create(
            event_id=event.id,
            buyer_user_id=owner.id,
            buyer_email=owner.email,
            price=event.price,
            now=NOW,
        )
        for _ in range(3)
    ]
    for ticket in created:
        TicketSqlAlchemyRepository(database).save(ticket)
    return [ticket.id for ticket in created]


def _charge(ticket_id: TicketId, seconds: int) -> Charge:
    return Charge.create(
        ticket_id=ticket_id,
        outcome=ChargeOutcome.APPROVED,
        due_at=NOW + timedelta(seconds=seconds),
    )


def test_due_charges_come_in_order_until_they_are_settled(
    database: Engine, ticket_ids: list[TicketId]
) -> None:
    repository = ChargeSqlAlchemyRepository(database)
    late, early, future = (
        _charge(ticket_id, seconds)
        for ticket_id, seconds in zip(ticket_ids, (0, -5, 1), strict=True)
    )
    for charge in (late, early, future):
        repository.save(charge)
    assert repository.list_due_ids(NOW) == [early.id, late.id]

    early.settle(NOW)
    repository.save(early)

    assert repository.list_due_ids(NOW) == [late.id]
    found = repository.find_by_id(early.id)
    assert found is not None
    assert (found.ticket_id, found.outcome, found.due_at, found.settled_at) == (
        early.ticket_id,
        ChargeOutcome.APPROVED,
        early.due_at,
        NOW,
    )
    repository.delete(early.id)
    assert repository.find_by_id(early.id) is None


def test_a_ticket_is_charged_only_once(database: Engine, ticket_ids: list[TicketId]) -> None:
    repository = ChargeSqlAlchemyRepository(database)
    repository.save(_charge(ticket_ids[0], 0))

    with pytest.raises(IntegrityError):
        repository.save(_charge(ticket_ids[0], 0))
