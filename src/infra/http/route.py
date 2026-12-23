from dataclasses import dataclass

from infra.http.handler import Handler


@dataclass(frozen=True, slots=True)
class HttpRoute:
    method: str
    path: str
    handler: Handler
