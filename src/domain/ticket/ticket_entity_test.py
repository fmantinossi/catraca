from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest

from domain._shared.errors import AppError
from domain.event.event_id_vo import EventId
from domain.event.price_vo import Price
from domain.ticket.errors import (
    TicketAlreadyUsedError,
    TicketNotConfirmedError,
    TicketNotPendingError,
)
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_status_vo import OCCUPYING_STATUSES, TicketStatus
from domain.user.email_vo import Email

NOW = datetime(2030, 1, 1, tzinfo=UTC)
ACTIONS: dict[str, Callable[[Ticket], None]] = {
    "confirm": Ticket.confirm,
    "decline": Ticket.decline,
    "cancel": Ticket.cancel,
    "refund": Ticket.refund,
    "check_in": lambda ticket: ticket.check_in(NOW),
}
ALLOWED = {
    (TicketStatus.PENDING, "confirm"): TicketStatus.CONFIRMED,
    (TicketStatus.PENDING, "decline"): TicketStatus.DECLINED,
    (TicketStatus.PENDING, "cancel"): TicketStatus.CANCELLED,
    (TicketStatus.CONFIRMED, "refund"): TicketStatus.REFUNDED,
    (TicketStatus.CONFIRMED, "check_in"): TicketStatus.CONFIRMED,
}


def _ticket(status: TicketStatus = TicketStatus.PENDING) -> Ticket:
    ticket = Ticket.create(
        event_id=EventId.generate(),
        buyer_user_id=None,
        buyer_email=Email.create("ana@x.com"),
        price=Price.create("100"),
        now=NOW,
    )
    return Ticket.restore(
        ticket_id=ticket.id.value,
        event_id=ticket.event_id.value,
        buyer_user_id=None,
        buyer_email=ticket.buyer_email.value,
        code=ticket.code.value,
        status=status.value,
        price_paid_cents=ticket.price_paid.cents,
        checked_in_at=None,
        created_at=NOW,
    )


def test_new_ticket_is_pending_with_its_own_code_and_the_given_price() -> None:
    event_id = EventId.generate()

    def create() -> Ticket:
        return Ticket.create(
            event_id=event_id,
            buyer_user_id=None,
            buyer_email=Email.create("ana@x.com"),
            price=Price.create("100"),
            now=NOW,
        )

    first, second = create(), create()

    assert (first.event_id, first.status, first.price_paid.cents, first.checked_in_at) == (
        event_id,
        TicketStatus.PENDING,
        10_000,
        None,
    )
    assert first.id != second.id
    assert first.code != second.code


@pytest.mark.parametrize("status", TicketStatus)
@pytest.mark.parametrize("action", ACTIONS)
def test_only_the_transitions_of_the_brief_are_possible(status: TicketStatus, action: str) -> None:
    ticket = _ticket(status)
    expected = ALLOWED.get((status, action))

    if expected is None:
        with pytest.raises(AppError):
            ACTIONS[action](ticket)
        assert (ticket.status, ticket.checked_in_at) == (status, None)
    else:
        ACTIONS[action](ticket)
        assert ticket.status is expected


def test_each_refusal_has_its_own_error() -> None:
    with pytest.raises(TicketNotPendingError):
        _ticket(TicketStatus.DECLINED).confirm()
    with pytest.raises(TicketNotConfirmedError, match="Ingresso não confirmado"):
        _ticket().check_in(NOW)


def test_check_in_happens_once_and_survives_the_refund() -> None:
    ticket = _ticket(TicketStatus.CONFIRMED)
    ticket.check_in(NOW)

    with pytest.raises(TicketAlreadyUsedError, match="Ingresso já utilizado"):
        ticket.check_in(NOW + timedelta(minutes=1))
    ticket.refund()

    assert (ticket.status, ticket.checked_in_at) == (TicketStatus.REFUNDED, NOW)


def test_only_pending_and_confirmed_occupy_a_seat() -> None:
    assert {TicketStatus.PENDING, TicketStatus.CONFIRMED} == OCCUPYING_STATUSES
