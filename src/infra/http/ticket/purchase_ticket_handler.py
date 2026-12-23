from infra.http.types import HttpRequest, HttpResponse, redirect
from usecase.ticket.purchase_ticket_dto import PurchaseTicketInput
from usecase.ticket.purchase_ticket_usecase import PurchaseTicketUseCase


class PurchaseTicketHandler:
    def __init__(self, purchase_ticket: PurchaseTicketUseCase) -> None:
        self._purchase_ticket = purchase_ticket

    def handle(self, req: HttpRequest) -> HttpResponse:
        self._purchase_ticket.execute(
            PurchaseTicketInput(
                event_id=req.params["event_id"],
                card_number=req.form.get("card_number", ""),
                buyer_email=req.actor.email,
                buyer_user_id=req.actor.id,
            )
        )
        return redirect("/meus-ingressos")
