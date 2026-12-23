from infra.http.types import HttpRequest, HttpResponse
from usecase.ticket.get_partner_ticket_dto import GetPartnerTicketInput
from usecase.ticket.get_partner_ticket_usecase import GetPartnerTicketUseCase


class GetPartnerTicketHandler:
    def __init__(self, get_ticket: GetPartnerTicketUseCase) -> None:
        self._get_ticket = get_ticket

    def handle(self, req: HttpRequest) -> HttpResponse:
        ticket = self._get_ticket.execute(GetPartnerTicketInput(req.params["ticket_id"]))
        return HttpResponse(
            200,
            {
                "ticketId": ticket.id,
                "code": ticket.code,
                "eventId": ticket.event_id,
                "status": ticket.status.value,
                "checkedIn": ticket.checked_in,
            },
        )
