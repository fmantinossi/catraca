from collections.abc import Iterable

from domain._shared.pagination import PageInput, PageOutput
from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId
from domain.event.event_queries import EventView
from domain.event.event_status_vo import EventStatus
from domain.ticket.ticket_status_vo import OCCUPYING_STATUSES
from domain.user.user_id_vo import UserId
from infra.repository.event.event_in_memory_repository import EventInMemoryRepository
from infra.repository.ticket.ticket_in_memory_repository import TicketInMemoryRepository


class EventInMemoryQueries:
    """Le os mesmos eventos e ingressos gravados nos repositorios fake."""

    def __init__(self, events: EventInMemoryRepository, tickets: TicketInMemoryRepository) -> None:
        self._events = events.events
        self._tickets = tickets.tickets

    def list_by_organizer(self, organizer_id: UserId, page: PageInput) -> PageOutput[EventView]:
        owned = (event for event in self._events.values() if event.is_owned_by(organizer_id))
        return self._page(sorted(owned, key=lambda event: event.created_at, reverse=True), page)

    def list_published(self, page: PageInput) -> PageOutput[EventView]:
        published = (event for event in self._events.values() if _is_published(event))
        return self._page(sorted(published, key=lambda event: event.starts_at.value), page)

    def detail_for_organizer(self, event_id: EventId, organizer_id: UserId) -> EventView | None:
        event = self._events.get(event_id)
        return self._to_view(event) if event and event.is_owned_by(organizer_id) else None

    def published_detail(self, event_id: EventId) -> EventView | None:
        event = self._events.get(event_id)
        return self._to_view(event) if event and _is_published(event) else None

    def _page(self, events: Iterable[Event], page: PageInput) -> PageOutput[EventView]:
        views = [self._to_view(event) for event in events]
        return PageOutput(
            items=views[page.offset : page.offset + page.page_size],
            page=page.page,
            page_size=page.page_size,
            total=len(views),
        )

    def _to_view(self, event: Event) -> EventView:
        occupied = sum(
            ticket.event_id == event.id and ticket.status in OCCUPYING_STATUSES
            for ticket in self._tickets.values()
        )
        cancelled = event.status is EventStatus.CANCELLED
        return EventView(
            id=event.id.value,
            organizer_id=event.organizer_id.value,
            name=event.name,
            starts_at=event.starts_at.value,
            venue=event.venue,
            capacity=event.capacity.value,
            price_cents=event.price.cents,
            status=event.status,
            available_seats=0 if cancelled else event.capacity.value - occupied,
        )


def _is_published(event: Event) -> bool:
    return event.status is EventStatus.PUBLISHED
