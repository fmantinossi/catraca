from domain.ticket.ticket_status_vo import TicketStatus
from infra.http.json_body import json_object, text_field
from infra.http.types import HttpRequest, HttpResponse
from usecase.ticket.purchase_ticket_dto import PurchaseTicketInput
from usecase.ticket.purchase_ticket_usecase import PurchaseTicketUseCase


class PurchasePartnerTicketHandler:
    def __init__(self, purchase_ticket: PurchaseTicketUseCase) -> None:
        self._purchase_ticket = purchase_ticket

    def handle(self, req: HttpRequest) -> HttpResponse:
        body = json_object(req.body)
        ticket = self._purchase_ticket.execute(
            PurchaseTicketInput(
                event_id=req.params["event_id"],
                card_number=text_field(body, "cardNumber"),
                buyer_email=text_field(body, "buyerEmail"),
            )
        )
        return HttpResponse(
            202,
            {
                "ticketId": ticket.ticket_id,
                "code": ticket.code,
                "status": TicketStatus.PENDING.value,
            },
        )
