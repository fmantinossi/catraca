"""Leitura do corpo JSON. O Content-Type nao e exigido: vale o que veio no corpo."""

import json
from collections.abc import Mapping
from typing import NoReturn

from domain._shared.errors import DomainError


class InvalidJsonBodyError(DomainError):
    code = "INVALID_JSON_BODY"

    def __init__(self) -> None:
        super().__init__("Corpo da requisição inválido")


def json_object(body: bytes) -> Mapping[str, object]:
    try:
        value = json.loads(body.decode("utf-8"), parse_constant=_refuse_constant)
    except (ValueError, RecursionError):
        # RecursionError: listas ou objetos aninhados demais.
        raise InvalidJsonBodyError from None
    if not isinstance(value, dict):
        raise InvalidJsonBodyError
    return value


def text_field(body: Mapping[str, object], name: str) -> str:
    """Campo obrigatorio. Numero nao vira texto."""
    value = body.get(name)
    if not isinstance(value, str):
        raise InvalidJsonBodyError
    return value


def _refuse_constant(name: str) -> NoReturn:
    """NaN e Infinity: o modulo json aceita, mas nao sao JSON."""
    raise ValueError(name)
