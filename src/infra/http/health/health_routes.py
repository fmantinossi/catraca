from infra.http.health.get_health_handler import GetHealthHandler
from infra.http.route import HttpRoute


def health_routes(get_health: GetHealthHandler) -> list[HttpRoute]:
    return [HttpRoute("GET", "/health", get_health)]
