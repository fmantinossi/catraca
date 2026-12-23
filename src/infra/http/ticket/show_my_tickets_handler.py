from infra.http.page_query import page_input
from infra.http.types import HttpRequest, HttpResponse
from infra.http.views import Views
from usecase.ticket.list_my_tickets_dto import ListMyTicketsInput
from usecase.ticket.list_my_tickets_usecase import ListMyTicketsUseCase


class ShowMyTicketsHandler:
    def __init__(self, views: Views, list_tickets: ListMyTicketsUseCase) -> None:
        self._views = views
        self._list_tickets = list_tickets

    def handle(self, req: HttpRequest) -> HttpResponse:
        tickets = self._list_tickets.execute(ListMyTicketsInput(req.actor_id, page_input(req)))
        return HttpResponse(200, self._views.render("ticket/my_tickets.html", req, tickets=tickets))
