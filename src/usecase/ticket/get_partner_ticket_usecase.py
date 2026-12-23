from domain.ticket.errors import TicketNotFoundError
from domain.ticket.ticket_id_vo import TicketId
from domain.ticket.ticket_queries import TicketQueries, TicketView
from usecase.ticket.get_partner_ticket_dto import GetPartnerTicketInput


class GetPartnerTicketUseCase:
    """O parceiro consulta ingresso de qualquer canal de venda."""

    def __init__(self, tickets: TicketQueries) -> None:
        self._tickets = tickets

    def execute(self, data: GetPartnerTicketInput) -> TicketView:
        ticket = self._tickets.detail(TicketId.create(data.ticket_id))
        if ticket is None:
            raise TicketNotFoundError
        return ticket
