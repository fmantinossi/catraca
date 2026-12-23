"""Ponte entre o FastAPI e os handlers. So este arquivo conhece o framework web."""

from collections.abc import Awaitable, Callable, Iterable
from dataclasses import replace
from urllib.parse import parse_qsl

from fastapi import FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse

from domain._shared.errors import NotFoundError
from infra.http.error_handler import ErrorHandler
from infra.http.middleware.partner_api_middleware import PartnerApiMiddleware
from infra.http.middleware.session_middleware import SessionMiddleware
from infra.http.route import HttpRoute
from infra.http.types import HttpRequest, HttpResponse

_FORM = "application/x-www-form-urlencoded"

Handle = Callable[[HttpRequest], HttpResponse]
Endpoint = Callable[[Request], Awaitable[Response]]


class PageNotFoundError(NotFoundError):
    code = "NOT_FOUND"


def _unknown_route(req: HttpRequest) -> HttpResponse:
    raise PageNotFoundError("Página não encontrada")


def build_fastapi(
    routes: Iterable[HttpRoute],
    session: SessionMiddleware,
    errors: ErrorHandler,
    partner_api: PartnerApiMiddleware,
) -> FastAPI:
    # redirect_slashes=False: "/organizador/" e rota desconhecida, como qualquer outra.
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)

    def endpoint_for(handle: Handle) -> Endpoint:
        def dispatch(req: HttpRequest) -> HttpResponse:
            is_partner = partner_api.covers(req.path)
            try:
                if not is_partner:
                    req = session.identify(req)
                return handle(req)
            except Exception as error:
                translator = partner_api if is_partner else errors
                return translator.to_http_response(error, req)

        async def endpoint(request: Request) -> Response:
            req = _to_http_request(request)
            # A chave do parceiro e conferida antes de ler o corpo.
            refusal = partner_api.refuse(req) if partner_api.covers(req.path) else None
            if refusal is not None:
                return _to_framework_response(refusal)
            req = _with_body(req, await request.body())
            # Handlers sao sincronos: rodam no threadpool para nao travar o event loop.
            return _to_framework_response(await run_in_threadpool(dispatch, req))

        return endpoint

    for route in routes:
        methods = ["GET", "HEAD"] if route.method == "GET" else [route.method]
        app.add_route(route.path, endpoint_for(route.handler.handle), methods=methods)

    unknown = endpoint_for(_unknown_route)

    async def not_found(request: Request, _: Exception) -> Response:
        return await unknown(request)

    app.add_exception_handler(404, not_found)
    app.add_exception_handler(405, not_found)
    return app


def _to_http_request(request: Request) -> HttpRequest:
    """Tudo menos o corpo."""
    return HttpRequest(
        method=request.method,
        # O mesmo valor que o roteador usa. request.url depende do cabecalho Host.
        path=request.scope["path"],
        params={key: str(value) for key, value in request.path_params.items()},
        query=dict(request.query_params),
        headers=dict(request.headers),
        cookies=request.cookies,
    )


def _with_body(req: HttpRequest, body: bytes) -> HttpRequest:
    if req.headers.get("content-type", "").split(";")[0].strip().lower() != _FORM:
        return replace(req, body=body)
    form = dict(parse_qsl(body.decode("utf-8", "replace"), keep_blank_values=True))
    return replace(req, body=body, form=form)


def _to_framework_response(res: HttpResponse) -> Response:
    headers = {"Cache-Control": "no-store", **res.headers}
    if isinstance(res.body, str):
        return HTMLResponse(res.body, res.status, headers)
    return JSONResponse(res.body, res.status, headers)
