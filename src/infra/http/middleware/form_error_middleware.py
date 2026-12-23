from dataclasses import replace

from domain._shared.errors import ConflictError, DomainError
from infra.http.handler import Handler
from infra.http.types import HttpRequest, HttpResponse


class FormErrorMiddleware:
    """Envolve o handler de um formulario e, se os dados forem recusados, reexibe a pagina.

    A pagina e o handler do GET correspondente: ele recebe os mesmos `params`, os valores
    enviados em `form` e o motivo em `form_error`. O status e o do erro.
    """

    def __init__(self, page: Handler, handler: Handler) -> None:
        self._page = page
        self._handler = handler

    def handle(self, req: HttpRequest) -> HttpResponse:
        try:
            return self._handler.handle(req)
        except (DomainError, ConflictError) as error:
            page = self._page.handle(replace(req, form_error=error))
            return replace(page, status=error.status)
