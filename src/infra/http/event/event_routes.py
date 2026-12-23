from domain.user.role_vo import Role
from infra.http.handler import Handler
from infra.http.middleware.form_error_middleware import FormErrorMiddleware
from infra.http.middleware.role_middleware import RoleMiddleware
from infra.http.route import HttpRoute

_EVENTS = "/organizador/eventos"


def event_routes(
    *,
    show_storefront: Handler,
    show_storefront_event: Handler,
    show_organizer_events: Handler,
    show_new_event_form: Handler,
    create_event: Handler,
    show_managed_event: Handler,
    edit_event: Handler,
    publish_event: Handler,
) -> list[HttpRoute]:
    def organizer(method: str, path: str, handler: Handler) -> HttpRoute:
        return HttpRoute(method, path, RoleMiddleware(Role.ORGANIZER, handler))

    create = FormErrorMiddleware(show_new_event_form, create_event)
    edit = FormErrorMiddleware(show_managed_event, edit_event)
    publish = FormErrorMiddleware(show_managed_event, publish_event)
    return [
        HttpRoute("GET", "/", show_storefront),
        HttpRoute("GET", "/eventos/{event_id}", show_storefront_event),
        organizer("GET", "/organizador", show_organizer_events),
        # Antes de {event_id}: vale a primeira rota que casar.
        organizer("GET", f"{_EVENTS}/novo", show_new_event_form),
        organizer("POST", _EVENTS, create),
        organizer("GET", f"{_EVENTS}/{{event_id}}", show_managed_event),
        organizer("POST", f"{_EVENTS}/{{event_id}}/editar", edit),
        organizer("POST", f"{_EVENTS}/{{event_id}}/publicar", publish),
    ]
