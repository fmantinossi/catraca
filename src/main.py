"""Raiz de composicao da web. Cada feature entra com um compose_<feature>.py e uma linha aqui."""

from fastapi import FastAPI

from compose_health import compose_health
from compose_shared import build_shared
from config.env import Config, load_config
from infra.http.error_handler import ErrorHandler
from infra.http.fastapi_adapter import build_fastapi


def build_app(config: Config) -> FastAPI:
    shared = build_shared(config)
    routes = [
        *compose_health(shared),
    ]
    return build_fastapi(routes, ErrorHandler())


def create_app() -> FastAPI:
    """Entrada do Uvicorn (--factory)."""
    return build_app(load_config())
