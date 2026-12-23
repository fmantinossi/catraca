import logging

from domain._shared.errors import AppError, NotFoundError, UnauthenticatedError
from infra.http.types import HttpRequest, HttpResponse, redirect
from infra.http.views import Views

_logger = logging.getLogger("catraca.http")


class ErrorHandler:
    """Traduz em pagina toda excecao que saiu de um handler."""

    def __init__(self, views: Views) -> None:
        self._views = views

    def to_http_response(self, error: Exception, req: HttpRequest) -> HttpResponse:
        if isinstance(error, UnauthenticatedError):
            return redirect("/entrar")
        if isinstance(error, NotFoundError):
            # Sempre a mesma pagina: nao revela se o recurso existe e e de outra pessoa.
            return self._page(404, "Página não encontrada", req)
        if isinstance(error, AppError):
            return self._page(error.status, error.message, req)
        _logger.error("Erro inesperado em %s %s", req.method, req.path, exc_info=error)
        return self._page(500, "Algo deu errado. Tente de novo em instantes", req)

    def _page(self, status: int, message: str, req: HttpRequest) -> HttpResponse:
        return HttpResponse(status, self._views.render("error.html", req, message=message))
