import logging
from hmac import compare_digest

from domain._shared.errors import NotFoundError
from infra.http.types import HttpRequest, HttpResponse

_PREFIX = "/api/partner"
_logger = logging.getLogger("catraca.http")


class PartnerApiMiddleware:
    """Fronteira da API de parceiros: exige a chave e so responde JSON.

    Vale para qualquer caminho sob o prefixo, exista ou nao a rota. A API nao tem sessao.
    """

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key.encode()

    def covers(self, path: str) -> bool:
        return path == _PREFIX or path.startswith(f"{_PREFIX}/")

    def refuse(self, req: HttpRequest) -> HttpResponse | None:
        """401 sem a chave certa; None deixa a requisicao seguir."""
        # O framework entrega os bytes do cabecalho decodificados em latin-1.
        received = req.headers.get("x-api-key", "").encode("latin-1", "replace")
        if compare_digest(received, self._api_key):
            return None
        return HttpResponse(401, {"error": "unauthorized"})

    def to_http_response(self, error: Exception, req: HttpRequest) -> HttpResponse:
        """O que nao e uma recusa prevista no contrato da rota (PartnerErrorMiddleware)."""
        if isinstance(error, NotFoundError):
            return HttpResponse(404, {"error": "not_found"})
        _logger.error("Erro inesperado em %s %s", req.method, req.path, exc_info=error)
        return HttpResponse(500, {"error": "internal_error"})
