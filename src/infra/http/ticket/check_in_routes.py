from domain.user.role_vo import Role
from infra.http.handler import Handler
from infra.http.middleware.role_middleware import RoleMiddleware
from infra.http.route import HttpRoute


def check_in_routes(*, check_in_ticket: Handler) -> list[HttpRoute]:
    return [
        HttpRoute(
            "POST",
            "/organizador/eventos/{event_id}/check-in",
            RoleMiddleware(Role.ORGANIZER, check_in_ticket),
        )
    ]
