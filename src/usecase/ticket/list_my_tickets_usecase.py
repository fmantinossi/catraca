from domain._shared.pagination import PageOutput
from domain.ticket.ticket_queries import PurchasedTicketView, TicketQueries
from domain.user.user_id_vo import UserId
from usecase.ticket.list_my_tickets_dto import ListMyTicketsInput


class ListMyTicketsUseCase:
    """So os ingressos comprados pela propria conta."""

    def __init__(self, tickets: TicketQueries) -> None:
        self._tickets = tickets

    def execute(self, data: ListMyTicketsInput) -> PageOutput[PurchasedTicketView]:
        return self._tickets.list_by_buyer(UserId.create(data.actor_id), data.page)
