"""Ciclo de vida do evento pelos casos de uso: criar, editar, publicar e ler, com posse."""

from datetime import UTC, datetime, timedelta

import pytest

from domain._shared.errors import AppError, NotFoundError
from domain._shared.pagination import PageInput
from domain.event.errors import (
    CapacityBelowOccupiedError,
    EventNotFoundError,
    StartsAtInPastError,
)
from domain.event.event_id_vo import EventId
from domain.event.event_queries import EventView
from domain.event.event_status_vo import EventStatus
from domain.event.price_vo import Price
from domain.ticket.ticket_entity import Ticket
from domain.user.email_vo import Email
from domain.user.user_id_vo import UserId
from infra.persistence.in_memory_unit_of_work import InMemoryUnitOfWork
from infra.queries.event.event_in_memory_queries import EventInMemoryQueries
from infra.queries.ticket.ticket_in_memory_queries import TicketInMemoryQueries
from infra.repository.event.event_in_memory_repository import EventInMemoryRepository
from infra.repository.ticket.ticket_in_memory_repository import TicketInMemoryRepository
from usecase.event.create_event_dto import CreateEventInput
from usecase.event.create_event_usecase import CreateEventUseCase
from usecase.event.edit_event_dto import EditEventInput
from usecase.event.edit_event_usecase import EditEventUseCase
from usecase.event.get_managed_event_dto import GetManagedEventInput
from usecase.event.get_managed_event_usecase import GetManagedEventUseCase
from usecase.event.get_storefront_event_dto import GetStorefrontEventInput
from usecase.event.get_storefront_event_usecase import GetStorefrontEventUseCase
from usecase.event.list_organizer_events_dto import ListOrganizerEventsInput
from usecase.event.list_organizer_events_usecase import ListOrganizerEventsUseCase
from usecase.event.list_storefront_events_dto import ListStorefrontEventsInput
from usecase.event.list_storefront_events_usecase import ListStorefrontEventsUseCase
from usecase.event.publish_event_dto import PublishEventInput
from usecase.event.publish_event_usecase import PublishEventUseCase

PAGE = PageInput(page=1, page_size=10)


class Scenario:
    """Dois organizadores, um rascunho da organizadora `owner` e um relogio que o teste adianta."""

    def __init__(self) -> None:
        self.now = datetime(2030, 1, 1, tzinfo=UTC)
        self.owner = UserId.generate().value
        self.stranger = UserId.generate().value
        self._events = EventInMemoryRepository()
        self._tickets = TicketInMemoryRepository()
        self._queries = EventInMemoryQueries(self._events, self._tickets)
        self._unit_of_work = InMemoryUnitOfWork()
        self.event_id = self.create()

    def create(self, capacity: str = "2") -> str:
        output = CreateEventUseCase(self._events, lambda: self.now).execute(
            CreateEventInput(self.owner, "Show", "2030-02-01T20:00", "Bar", capacity, "100")
        )
        return output.event_id

    def edit(self, actor: str, event_id: str, capacity: str = "5") -> None:
        EditEventUseCase(
            self._unit_of_work,
            self._events,
            TicketInMemoryQueries(self._tickets, self._events),
            lambda: self.now,
        ).execute(
            EditEventInput(actor, event_id, "Novo", "2030-03-01T20:00", "Casa", capacity, "50")
        )

    def publish(self, actor: str, event_id: str) -> None:
        PublishEventUseCase(self._unit_of_work, self._events, lambda: self.now).execute(
            PublishEventInput(actor, event_id)
        )

    def occupy(self, seats: int) -> None:
        for _ in range(seats):
            self._tickets.save(
                Ticket.create(
                    event_id=EventId.create(self.event_id),
                    buyer_user_id=None,
                    buyer_email=Email.create("ana@x.com"),
                    price=Price.create("100"),
                    now=self.now,
                )
            )

    def managed(self, actor: str, event_id: str) -> EventView:
        return GetManagedEventUseCase(self._queries).execute(GetManagedEventInput(actor, event_id))

    def public(self, event_id: str) -> EventView:
        return GetStorefrontEventUseCase(self._queries, lambda: self.now).execute(
            GetStorefrontEventInput(event_id)
        )

    def owned_ids(self, actor: str) -> list[str]:
        output = ListOrganizerEventsUseCase(self._queries).execute(
            ListOrganizerEventsInput(actor, PAGE)
        )
        return [event.id for event in output.items]

    def storefront_ids(self) -> list[str]:
        output = ListStorefrontEventsUseCase(self._queries, lambda: self.now).execute(
            ListStorefrontEventsInput(PAGE)
        )
        return [event.id for event in output.items]


def test_owner_edits_and_publishes_the_draft() -> None:
    scenario = Scenario()
    assert scenario.storefront_ids() == []
    with pytest.raises(EventNotFoundError):
        scenario.public(scenario.event_id)

    scenario.edit(scenario.owner, scenario.event_id)
    scenario.publish(scenario.owner, scenario.event_id)

    event = scenario.managed(scenario.owner, scenario.event_id)
    assert (event.name, event.venue, event.capacity, event.price_cents, event.status) == (
        "Novo",
        "Casa",
        5,
        5_000,
        EventStatus.PUBLISHED,
    )
    assert scenario.storefront_ids() == [scenario.event_id]
    assert scenario.public(scenario.event_id) == event


def test_invalid_event_is_not_saved() -> None:
    scenario = Scenario()

    with pytest.raises(AppError):
        scenario.create(capacity="0")

    assert scenario.owned_ids(scenario.owner) == [scenario.event_id]


def test_clock_decides_whether_the_start_is_in_the_future() -> None:
    scenario = Scenario()
    scenario.now += timedelta(days=90)

    with pytest.raises(StartsAtInPastError):
        scenario.edit(scenario.owner, scenario.event_id)
    with pytest.raises(StartsAtInPastError):
        scenario.publish(scenario.owner, scenario.event_id)


def test_foreign_missing_and_malformed_events_are_all_not_found() -> None:
    scenario = Scenario()
    before = scenario.managed(scenario.owner, scenario.event_id)

    for actor, event_id in [
        (scenario.stranger, scenario.event_id),
        (scenario.owner, EventId.generate().value),
        (scenario.owner, "abc"),
    ]:
        with pytest.raises(NotFoundError):
            scenario.managed(actor, event_id)
        with pytest.raises(NotFoundError):
            scenario.publish(actor, event_id)
        with pytest.raises(NotFoundError):
            # Mesmo com dados invalidos: a validacao nao pode revelar que o evento existe.
            scenario.edit(actor, event_id, capacity="0")

    assert scenario.owned_ids(scenario.stranger) == []
    assert scenario.managed(scenario.owner, scenario.event_id) == before


def test_occupied_seats_limit_the_new_capacity() -> None:
    scenario = Scenario()
    scenario.publish(scenario.owner, scenario.event_id)
    scenario.occupy(seats=2)

    with pytest.raises(CapacityBelowOccupiedError):
        scenario.edit(scenario.owner, scenario.event_id, capacity="1")
    assert scenario.managed(scenario.owner, scenario.event_id).available_seats == 0

    scenario.edit(scenario.owner, scenario.event_id, capacity="3")
    assert scenario.public(scenario.event_id).available_seats == 1
