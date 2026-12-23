from infra.http.handler import Handler
from infra.http.middleware.partner_error_middleware import PartnerErrorMiddleware
from infra.http.route import HttpRoute


def partner_routes(
    *, list_events: Handler, purchase_ticket: Handler, get_ticket: Handler
) -> list[HttpRoute]:
    """A chave nao aparece aqui: PartnerApiMiddleware a exige em todo caminho sob o prefixo."""
    return [
        HttpRoute("GET", "/api/partner/events", list_events),
        HttpRoute(
            "POST",
            "/api/partner/events/{event_id}/purchases",
            PartnerErrorMiddleware("event_not_available", purchase_ticket),
        ),
        HttpRoute(
            "GET",
            "/api/partner/tickets/{ticket_id}",
            PartnerErrorMiddleware("ticket_not_found", get_ticket),
        ),
    ]
