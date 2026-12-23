"""Tipos HTTP proprios: handlers nao conhecem o framework."""

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class HttpRequest:
    method: str
    path: str
    params: Mapping[str, str] = field(default_factory=dict)
    query: Mapping[str, str] = field(default_factory=dict)
    headers: Mapping[str, str] = field(default_factory=dict)
    # Corpo cru e, quando o tipo e application/x-www-form-urlencoded, os campos.
    body: bytes = b""
    form: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class HttpResponse:
    """`body` em texto vira HTML; em dicionario ou lista, JSON."""

    status: int
    body: str | Mapping[str, object] | list[object] = ""
    headers: Mapping[str, str] = field(default_factory=dict)
