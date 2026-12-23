from domain.event.event_id_vo import EventId
from domain.ticket.errors import TicketCodeTakenError
from domain.ticket.ticket_code_vo import TicketCode
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_id_vo import TicketId
from domain.ticket.ticket_status_vo import TicketStatus


class TicketInMemoryRepository:
    def __init__(self) -> None:
        # Compartilhado com TicketInMemoryQueries e EventInMemoryQueries.
        self.tickets: dict[TicketId, Ticket] = {}

    def find_by_id(self, ticket_id: TicketId) -> Ticket | None:
        return self.tickets.get(ticket_id)

    def find_by_id_for_update(self, ticket_id: TicketId) -> Ticket | None:
        return self.find_by_id(ticket_id)

    def find_by_code_for_update(self, event_id: EventId, code: TicketCode) -> Ticket | None:
        for ticket in self.tickets.values():
            if ticket.code == code and ticket.event_id == event_id:
                return ticket
        return None

    def save(self, ticket: Ticket) -> None:
        if any(t.code == ticket.code and t.id != ticket.id for t in self.tickets.values()):
            raise TicketCodeTakenError
        self.tickets[ticket.id] = ticket

    def cancel_all_of_event(self, event_id: EventId) -> None:
        for ticket in self.tickets.values():
            if ticket.event_id != event_id:
                continue
            if ticket.status is TicketStatus.CONFIRMED:
                ticket.refund()
            elif ticket.status is TicketStatus.PENDING:
                ticket.cancel()

    def delete(self, ticket_id: TicketId) -> None:
        self.tickets.pop(ticket_id, None)
