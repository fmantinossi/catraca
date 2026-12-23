"""Raiz de composicao da web. Cada feature entra com um compose_<feature>.py e uma linha aqui."""

from fastapi import FastAPI

from compose_cancel import compose_cancel
from compose_check_in import compose_check_in
from compose_dashboard import compose_dashboard
from compose_event import compose_event, compose_manage_page
from compose_health import compose_health
from compose_partner import compose_partner, compose_partner_api
from compose_shared import build_shared
from compose_ticket import compose_ticket
from compose_user import compose_session, compose_user
from config.env import Config, load_config
from infra.http.error_handler import ErrorHandler
from infra.http.fastapi_adapter import build_fastapi


def build_app(config: Config) -> FastAPI:
    shared = build_shared(config)
    # Features com secao na gestao recebem manage_page; a ordem abaixo e a ordem das secoes.
    manage_page = compose_manage_page(shared)
    compose_dashboard(shared, manage_page)
    routes = [
        *compose_health(shared),
        *compose_user(shared),
        *compose_event(shared, manage_page),
        *compose_ticket(shared),
        *compose_check_in(shared, manage_page),
        *compose_cancel(shared, manage_page),
        *compose_partner(shared),
    ]
    return build_fastapi(
        routes, compose_session(shared), ErrorHandler(shared.views), compose_partner_api(shared)
    )


def create_app() -> FastAPI:
    """Entrada do Uvicorn (--factory)."""
    return build_app(load_config())
