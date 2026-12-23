from domain.user.role_vo import Role
from infra.http.handler import Handler
from infra.http.middleware.form_error_middleware import FormErrorMiddleware
from infra.http.middleware.role_middleware import RoleMiddleware
from infra.http.route import HttpRoute


def cancel_routes(*, manage_page: Handler, cancel_event: Handler) -> list[HttpRoute]:
    cancel = RoleMiddleware(Role.ORGANIZER, FormErrorMiddleware(manage_page, cancel_event))
    return [HttpRoute("POST", "/organizador/eventos/{event_id}/cancelar", cancel)]
