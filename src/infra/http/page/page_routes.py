from domain.user.role_vo import Role
from infra.http.handler import Handler
from infra.http.middleware.role_middleware import RoleMiddleware
from infra.http.route import HttpRoute


def page_routes(*, show_home: Handler, show_organizer_area: Handler) -> list[HttpRoute]:
    return [
        HttpRoute("GET", "/", show_home),
        HttpRoute("GET", "/organizador", RoleMiddleware(Role.ORGANIZER, show_organizer_area)),
    ]
