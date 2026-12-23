import logging

from domain._shared.errors import AppError
from infra.http.types import HttpResponse

_logger = logging.getLogger("catraca.http")


class ErrorHandler:
    """Unico lugar que traduz excecao em resposta."""

    def to_http_response(self, error: Exception) -> HttpResponse:
        if isinstance(error, AppError):
            return HttpResponse(error.status, {"error": error.code})
        _logger.error("Erro inesperado", exc_info=error)
        return HttpResponse(500, {"error": "INTERNAL_ERROR"})
