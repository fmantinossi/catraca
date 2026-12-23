from infra.http.handler import Handler
from infra.http.middleware.form_error_middleware import FormErrorMiddleware
from infra.http.route import HttpRoute


def user_routes(
    *,
    show_register_form: Handler,
    register_user: Handler,
    show_login_form: Handler,
    authenticate_user: Handler,
    end_session: Handler,
) -> list[HttpRoute]:
    return [
        HttpRoute("GET", "/cadastro", show_register_form),
        HttpRoute("POST", "/cadastro", FormErrorMiddleware(show_register_form, register_user)),
        HttpRoute("GET", "/entrar", show_login_form),
        HttpRoute("POST", "/entrar", FormErrorMiddleware(show_login_form, authenticate_user)),
        HttpRoute("POST", "/sair", end_session),
    ]
