from typing import Protocol

from infra.http.types import HttpRequest, HttpResponse


class Handler(Protocol):
    def handle(self, req: HttpRequest) -> HttpResponse: ...
