from domain._shared.errors import DomainError, NotFoundError
from domain.event.errors import SoldOutError
from infra.http.handler import Handler
from infra.http.types import HttpRequest, HttpResponse


class PartnerErrorMiddleware:
    """Envolve um handler da API e traduz as recusas previstas nos codigos do contrato.

    `not_found` e o codigo do recurso da rota; vale tambem para id mal formado.
    """

    def __init__(self, not_found: str, handler: Handler) -> None:
        self._not_found = not_found
        self._handler = handler

    def handle(self, req: HttpRequest) -> HttpResponse:
        try:
            return self._handler.handle(req)
        except DomainError:
            return HttpResponse(422, {"error": "invalid_request"})
        except NotFoundError:
            return HttpResponse(404, {"error": self._not_found})
        except SoldOutError:
            return HttpResponse(409, {"error": "sold_out"})
