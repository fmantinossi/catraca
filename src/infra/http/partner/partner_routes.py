from infra.http.handler import Handler
from infra.http.route import HttpRoute


def partner_routes(*, list_events: Handler) -> list[HttpRoute]:
    return [HttpRoute("GET", "/api/partner/events", list_events)]
