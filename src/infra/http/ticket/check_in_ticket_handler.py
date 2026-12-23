from dataclasses import replace

from domain._shared.errors import AppError
from domain.event.errors import EventCancelledError
from domain.ticket.errors import (
    InvalidTicketCodeError,
    TicketAlreadyUsedError,
    TicketNotConfirmedError,
)
from infra.http.handler import Handler
from infra.http.types import HttpRequest, HttpResponse, SectionMessage
from usecase.ticket.check_in_ticket_dto import CheckInResult, CheckInTicketInput
from usecase.ticket.check_in_ticket_usecase import CheckInTicketUseCase

# Os erros ja tem o texto exato de R10 e o status.
_REFUSALS: dict[CheckInResult, AppError] = {
    CheckInResult.INVALID_CODE: InvalidTicketCodeError(),
    CheckInResult.EVENT_CANCELLED: EventCancelledError(),
    CheckInResult.NOT_CONFIRMED: TicketNotConfirmedError(),
    CheckInResult.ALREADY_USED: TicketAlreadyUsedError(),
}


class CheckInTicketHandler:
    """Responde com a pagina de gestao e a mensagem na secao, sem redirecionar.

    Um redirecionamento levaria a mensagem na URL, e recarregar repetiria `Entrada liberada`.
    """

    def __init__(self, manage_page: Handler, check_in_ticket: CheckInTicketUseCase) -> None:
        self._manage_page = manage_page
        self._check_in_ticket = check_in_ticket

    def handle(self, req: HttpRequest) -> HttpResponse:
        result = self._check_in_ticket.execute(
            CheckInTicketInput(req.actor_id, req.params["event_id"], req.form.get("code", ""))
        )
        refusal = None if result is CheckInResult.ADMITTED else _REFUSALS[result]
        text = refusal.message if refusal else "Entrada liberada"
        message = SectionMessage("check-in", text, success=refusal is None)
        page = self._manage_page.handle(replace(req, section_message=message))
        return replace(page, status=refusal.status if refusal else 200)
