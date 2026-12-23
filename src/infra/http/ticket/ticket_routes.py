from domain.user.role_vo import Role
from infra.http.handler import Handler
from infra.http.middleware.form_error_middleware import FormErrorMiddleware
from infra.http.middleware.role_middleware import RoleMiddleware
from infra.http.route import HttpRoute


def ticket_routes(
    *, show_event: Handler, purchase_ticket: Handler, show_my_tickets: Handler
) -> list[HttpRoute]:
    purchase = FormErrorMiddleware(show_event, purchase_ticket)
    return [
        HttpRoute(
            "POST", "/eventos/{event_id}/comprar", RoleMiddleware(Role.PARTICIPANT, purchase)
        ),
        HttpRoute("GET", "/meus-ingressos", RoleMiddleware(Role.PARTICIPANT, show_my_tickets)),
    ]
