from domain._shared.pagination import PageInput, PageOutput
from domain.event.event_id_vo import EventId
from domain.event.event_status_vo import EventStatus
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_id_vo import TicketId
from domain.ticket.ticket_queries import EventDashboard, PurchasedTicketView, TicketView
from domain.ticket.ticket_status_vo import OCCUPYING_STATUSES, TicketStatus
from domain.user.user_id_vo import UserId
from infra.repository.event.event_in_memory_repository import EventInMemoryRepository
from infra.repository.ticket.ticket_in_memory_repository import TicketInMemoryRepository


class TicketInMemoryQueries:
    """Le os mesmos ingressos e eventos gravados nos repositorios fake."""

    def __init__(self, tickets: TicketInMemoryRepository, events: EventInMemoryRepository) -> None:
        self._tickets = tickets.tickets
        self._events = events.events

    def count_occupied(self, event_id: EventId) -> int:
        return sum(
            ticket.event_id == event_id and ticket.status in OCCUPYING_STATUSES
            for ticket in self._tickets.values()
        )

    def list_by_buyer(
        self, buyer_user_id: UserId, page: PageInput
    ) -> PageOutput[PurchasedTicketView]:
        bought = [t for t in self._tickets.values() if t.buyer_user_id == buyer_user_id]
        bought.sort(key=lambda ticket: ticket.created_at, reverse=True)
        return PageOutput(
            items=[self._to_view(t) for t in bought[page.offset : page.offset + page.page_size]],
            page=page.page,
            page_size=page.page_size,
            total=len(bought),
        )

    def detail(self, ticket_id: TicketId) -> TicketView | None:
        ticket = self._tickets.get(ticket_id)
        if ticket is None:
            return None
        return TicketView(
            id=ticket.id.value,
            code=ticket.code.value,
            event_id=ticket.event_id.value,
            status=ticket.status,
            checked_in=ticket.checked_in_at is not None,
        )

    def event_dashboard(self, event_id: EventId, organizer_id: UserId) -> EventDashboard | None:
        event = self._events.get(event_id)
        if event is None or not event.is_owned_by(organizer_id):
            return None
        sold = [t for t in self._tickets.values() if t.event_id == event_id]
        confirmed = [t for t in sold if t.status is TicketStatus.CONFIRMED]
        cancelled = event.status is EventStatus.CANCELLED
        available = 0 if cancelled else event.capacity.value - self.count_occupied(event_id)
        return EventDashboard(
            confirmed=len(confirmed),
            pending=sum(t.status is TicketStatus.PENDING for t in sold),
            checked_in=sum(t.checked_in_at is not None for t in confirmed),
            available_seats=available,
            revenue_cents=sum(t.price_paid.cents for t in confirmed),
            refunded=sum(t.status is TicketStatus.REFUNDED for t in sold),
        )

    def _to_view(self, ticket: Ticket) -> PurchasedTicketView:
        event = self._events[ticket.event_id]
        return PurchasedTicketView(
            id=ticket.id.value,
            code=ticket.code.value,
            status=ticket.status,
            price_paid_cents=ticket.price_paid.cents,
            event_name=event.name,
            event_starts_at=event.starts_at.value,
            event_venue=event.venue,
        )
