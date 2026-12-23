from typing import Protocol

from domain.event.event_id_vo import EventId
from domain.ticket.ticket_code_vo import TicketCode
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_id_vo import TicketId


class TicketRepository(Protocol):
    """As leituras `for_update` travam o ingresso ate o fim da transacao.

    Trave antes o evento (EventRepository.find_by_id_for_update): a ordem e sempre essa.
    """

    def find_by_id(self, ticket_id: TicketId) -> Ticket | None: ...

    def find_by_id_for_update(self, ticket_id: TicketId) -> Ticket | None: ...

    def find_by_code_for_update(self, event_id: EventId, code: TicketCode) -> Ticket | None:
        """Codigo de outro evento devolve None, como o inexistente."""
        ...

    def save(self, ticket: Ticket) -> None:
        """Upsert por id. Codigo de outro ingresso: TicketCodeTakenError."""
        ...

    def cancel_all_of_event(self, event_id: EventId) -> None:
        """Aplica Ticket.refund aos confirmados e Ticket.cancel aos pendentes do evento (R11).

        Chame com o evento travado: nenhuma compra entra entre o cancelamento e esta gravacao.
        """
        ...

    def delete(self, ticket_id: TicketId) -> None: ...
