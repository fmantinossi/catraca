from datetime import datetime
from typing import Self

from domain.event.capacity_vo import Capacity
from domain.event.errors import (
    CapacityBelowOccupiedError,
    EventAlreadyPublishedError,
    EventCancelledError,
    EventNotAvailableError,
    EventNotPublishedError,
    InvalidEventNameError,
    InvalidVenueError,
    SoldOutError,
    StartsAtInPastError,
)
from domain.event.event_id_vo import EventId
from domain.event.event_status_vo import EventStatus
from domain.event.price_vo import Price
from domain.event.starts_at_vo import StartsAt
from domain.user.user_id_vo import UserId

_MAX_NAME_LENGTH = 120
_MAX_VENUE_LENGTH = 200


class Event:
    def __init__(
        self,
        event_id: EventId,
        organizer_id: UserId,
        name: str,
        starts_at: StartsAt,
        venue: str,
        capacity: Capacity,
        price: Price,
        status: EventStatus,
        created_at: datetime,
    ) -> None:
        self._id = event_id
        self._organizer_id = organizer_id
        self._name = name
        self._starts_at = starts_at
        self._venue = venue
        self._capacity = capacity
        self._price = price
        self._status = status
        self._created_at = created_at

    @classmethod
    def create(
        cls,
        *,
        organizer_id: UserId,
        name: str,
        starts_at: str,
        venue: str,
        capacity: str,
        price: str,
        now: datetime,
    ) -> Self:
        """Todo evento nasce rascunho. Os valores chegam como digitados no formulario."""
        return cls(
            EventId.generate(),
            organizer_id,
            _valid_name(name),
            _future_start(starts_at, now),
            _valid_venue(venue),
            Capacity.create(capacity),
            Price.create(price),
            EventStatus.DRAFT,
            now,
        )

    @classmethod
    def restore(
        cls,
        *,
        event_id: str,
        organizer_id: str,
        name: str,
        starts_at: datetime,
        venue: str,
        capacity: int,
        price_cents: int,
        status: str,
        created_at: datetime,
    ) -> Self:
        return cls(
            EventId.create(event_id),
            UserId.create(organizer_id),
            name,
            StartsAt.restore(starts_at),
            venue,
            Capacity.restore(capacity),
            Price.restore(price_cents),
            EventStatus.create(status),
            created_at,
        )

    def edit(
        self,
        *,
        name: str,
        starts_at: str,
        venue: str,
        capacity: str,
        price: str,
        occupied_seats: int,
        now: datetime,
    ) -> None:
        """Muda tudo ou nada: a atribuicao so ocorre depois de validar todos os valores.

        `occupied_seats` precisa ter sido contado com o evento travado.
        """
        self._ensure_not_cancelled()
        new_name = _valid_name(name)
        new_start = _future_start(starts_at, now)
        new_venue = _valid_venue(venue)
        new_capacity = Capacity.create(capacity)
        new_price = Price.create(price)
        if new_capacity.value < occupied_seats:
            raise CapacityBelowOccupiedError
        self._name, self._starts_at, self._venue = new_name, new_start, new_venue
        self._capacity, self._price = new_capacity, new_price

    def publish(self, now: datetime) -> None:
        self._ensure_not_cancelled()
        if self._status is EventStatus.PUBLISHED:
            raise EventAlreadyPublishedError
        _ensure_future(self._starts_at, now)
        self._status = EventStatus.PUBLISHED

    def cancel(self) -> None:
        """Irreversivel (R11). Vale tambem para evento ja iniciado.

        Os ingressos mudam na mesma transacao: TicketRepository.cancel_all_of_event.
        """
        self._ensure_not_cancelled()
        if self._status is not EventStatus.PUBLISHED:
            raise EventNotPublishedError
        self._status = EventStatus.CANCELLED

    def is_on_sale(self, now: datetime) -> bool:
        """Publicado, nao cancelado e com inicio no futuro. Ter vaga e outra pergunta.

        E a definicao do produto; as consultas a repetem em SQL (`_on_sale`), e um teste compara.
        """
        return self._status is EventStatus.PUBLISHED and self._starts_at.value > now

    def ensure_can_sell(self, occupied_seats: int, now: datetime) -> None:
        """`occupied_seats` precisa ter sido contado com o evento travado."""
        if not self.is_on_sale(now):
            raise EventNotAvailableError
        if occupied_seats >= self._capacity.value:
            raise SoldOutError

    def is_owned_by(self, user_id: UserId) -> bool:
        return self._organizer_id == user_id

    def _ensure_not_cancelled(self) -> None:
        if self._status is EventStatus.CANCELLED:
            raise EventCancelledError

    @property
    def id(self) -> EventId:
        return self._id

    @property
    def organizer_id(self) -> UserId:
        return self._organizer_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def starts_at(self) -> StartsAt:
        return self._starts_at

    @property
    def venue(self) -> str:
        return self._venue

    @property
    def capacity(self) -> Capacity:
        return self._capacity

    @property
    def price(self) -> Price:
        return self._price

    @property
    def status(self) -> EventStatus:
        return self._status

    @property
    def created_at(self) -> datetime:
        return self._created_at


def _valid_name(raw: str) -> str:
    name = raw.strip()
    if not name or len(name) > _MAX_NAME_LENGTH or not name.isprintable():
        raise InvalidEventNameError
    return name


def _valid_venue(raw: str) -> str:
    venue = raw.strip()
    if not venue or len(venue) > _MAX_VENUE_LENGTH or not venue.isprintable():
        raise InvalidVenueError
    return venue


def _future_start(raw: str, now: datetime) -> StartsAt:
    starts_at = StartsAt.create(raw)
    _ensure_future(starts_at, now)
    return starts_at


def _ensure_future(starts_at: StartsAt, now: datetime) -> None:
    if starts_at.value <= now:
        raise StartsAtInPastError
