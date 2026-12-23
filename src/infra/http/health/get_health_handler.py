from domain.health.database_health_gateway import DatabaseHealthGateway
from infra.http.types import HttpRequest, HttpResponse


class GetHealthHandler:
    def __init__(self, database: DatabaseHealthGateway) -> None:
        self._database = database

    def handle(self, req: HttpRequest) -> HttpResponse:
        if self._database.is_available():
            return HttpResponse(200, {"status": "ok"})
        return HttpResponse(503, {"status": "unavailable"})
