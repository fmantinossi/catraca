from datetime import UTC, datetime, timedelta
from typing import TypedDict, Unpack

import pytest

from domain._shared.errors import DomainError
from domain.event.errors import (
    CapacityBelowOccupiedError,
    EventAlreadyPublishedError,
    EventCancelledError,
    EventNotAvailableError,
    EventNotPublishedError,
    InvalidCapacityError,
    InvalidEventNameError,
    InvalidPriceError,
    InvalidVenueError,
    SoldOutError,
    StartsAtInPastError,
)
from domain.event.event_entity import Event
from domain.event.event_status_vo import EventStatus
from domain.user.user_id_vo import UserId

NOW = datetime(2030, 1, 1, 12, 0, tzinfo=UTC)
LATER = datetime(2030, 2, 1, tzinfo=UTC)
# 09:00 em Sao Paulo e exatamente o instante NOW.
RIGHT_NOW = "2030-01-01T09:00"


class Fields(TypedDict, total=False):
    name: str
    starts_at: str
    venue: str
    capacity: str
    price: str


VALID: Fields = {
    "name": " Show ",
    "starts_at": "2030-02-01T20:00",
    "venue": " Bar do Zé ",
    "capacity": "2",
    "price": "100,00",
}
INVALID: list[tuple[Fields, type[DomainError]]] = [
    ({"name": "  "}, InvalidEventNameError),
    ({"name": "a" * 121}, InvalidEventNameError),
    ({"name": "a\x00b"}, InvalidEventNameError),
    ({"venue": ""}, InvalidVenueError),
    ({"venue": "a" * 201}, InvalidVenueError),
    ({"capacity": "0"}, InvalidCapacityError),
    ({"price": "0"}, InvalidPriceError),
    ({"starts_at": RIGHT_NOW}, StartsAtInPastError),
]


def _create(**changes: Unpack[Fields]) -> Event:
    fields: Fields = {**VALID, **changes}
    return Event.create(organizer_id=UserId.generate(), now=NOW, **fields)


def _edit(event: Event, occupied_seats: int = 0, **changes: Unpack[Fields]) -> None:
    fields: Fields = {**VALID, **changes}
    event.edit(now=NOW, occupied_seats=occupied_seats, **fields)


def _in_status(status: EventStatus, starts_at: datetime = LATER) -> Event:
    return Event.restore(
        event_id=UserId.generate().value,
        organizer_id=UserId.generate().value,
        name="Show",
        starts_at=starts_at,
        venue="Bar",
        capacity=2,
        price_cents=100,
        status=status.value,
        created_at=NOW,
    )


def _values(event: Event) -> tuple[object, ...]:
    return (event.name, event.starts_at, event.venue, event.capacity, event.price, event.status)


def test_new_event_is_a_draft_with_clean_values() -> None:
    event = _create()

    assert (event.name, event.venue, event.status) == ("Show", "Bar do Zé", EventStatus.DRAFT)
    assert event.starts_at.value == datetime(2030, 2, 1, 23, 0, tzinfo=UTC)
    assert (event.capacity.value, event.price.cents) == (2, 10_000)


@pytest.mark.parametrize(("changes", "error"), INVALID)
def test_invalid_event_is_not_created(changes: Fields, error: type[DomainError]) -> None:
    with pytest.raises(error):
        _create(**changes)


@pytest.mark.parametrize(("changes", "error"), INVALID)
def test_invalid_edit_changes_nothing(changes: Fields, error: type[DomainError]) -> None:
    event = _in_status(EventStatus.PUBLISHED)
    before = _values(event)

    with pytest.raises(error):
        _edit(event, **changes)

    assert _values(event) == before


def test_edit_keeps_the_status() -> None:
    event = _in_status(EventStatus.PUBLISHED)

    _edit(event, name="Outro")

    assert (event.name, event.status) == ("Outro", EventStatus.PUBLISHED)


def test_draft_is_published_once() -> None:
    event = _create()
    event.publish(NOW)

    assert event.status is EventStatus.PUBLISHED
    with pytest.raises(EventAlreadyPublishedError):
        event.publish(NOW)


def test_draft_whose_start_has_passed_is_not_published() -> None:
    event = _in_status(EventStatus.DRAFT, starts_at=NOW)

    with pytest.raises(StartsAtInPastError):
        event.publish(NOW)
    assert event.status is EventStatus.DRAFT


@pytest.mark.parametrize("starts_at", [LATER, NOW - timedelta(days=1)])
def test_published_event_is_cancelled_once_even_after_it_starts(starts_at: datetime) -> None:
    event = _in_status(EventStatus.PUBLISHED, starts_at=starts_at)
    event.cancel()

    assert event.status is EventStatus.CANCELLED
    with pytest.raises(EventCancelledError):
        event.cancel()


def test_draft_is_not_cancelled_and_can_still_be_published() -> None:
    event = _create()

    with pytest.raises(EventNotPublishedError):
        event.cancel()
    event.publish(NOW)

    assert event.status is EventStatus.PUBLISHED


def test_cancelled_event_refuses_everything_even_with_invalid_values() -> None:
    event = _in_status(EventStatus.CANCELLED)

    with pytest.raises(EventCancelledError):
        _edit(event, capacity="0")
    with pytest.raises(EventCancelledError):
        event.publish(NOW)


def test_capacity_goes_down_only_to_the_occupied_seats() -> None:
    event = _in_status(EventStatus.PUBLISHED)
    before = _values(event)

    with pytest.raises(CapacityBelowOccupiedError) as refused:
        _edit(event, occupied_seats=2, capacity="1")
    assert refused.value.message == "A lotação não pode ficar menor que as vagas ocupadas"
    assert _values(event) == before

    _edit(event, occupied_seats=2, capacity="2")
    _edit(event, occupied_seats=2, capacity="3")
    assert event.capacity.value == 3


def test_only_a_published_event_with_a_free_seat_sells() -> None:
    published = _in_status(EventStatus.PUBLISHED)
    published.ensure_can_sell(occupied_seats=1, now=NOW)

    with pytest.raises(SoldOutError, match="Ingressos esgotados"):
        published.ensure_can_sell(occupied_seats=2, now=NOW)
    for status in (EventStatus.DRAFT, EventStatus.CANCELLED):
        with pytest.raises(EventNotAvailableError):
            _in_status(status).ensure_can_sell(occupied_seats=2, now=NOW)


def test_event_is_on_sale_only_until_it_starts() -> None:
    event = _in_status(EventStatus.PUBLISHED, starts_at=LATER)
    event.ensure_can_sell(occupied_seats=0, now=LATER - timedelta(microseconds=1))

    for now in (LATER, LATER + timedelta(days=1)):
        assert not event.is_on_sale(now)
        with pytest.raises(EventNotAvailableError):
            event.ensure_can_sell(occupied_seats=0, now=now)
