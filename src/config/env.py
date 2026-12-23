"""Unico ponto que le variaveis de ambiente."""

import math
import os
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Config:
    database_url: str
    # Multiplica a demora do gateway simulado. 1 no produto; menor, so em testes.
    gateway_delay_scale: float
    # Aceita em X-Api-Key por toda rota sob /api/partner.
    partner_api_key: str = field(repr=False)


def load_config() -> Config:
    return Config(
        database_url=_required("DATABASE_URL"),
        gateway_delay_scale=_non_negative("GATEWAY_DELAY_SCALE"),
        partner_api_key=_required("PARTNER_API_KEY"),
    )


def _required(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"Variavel de ambiente obrigatoria ausente: {name}")
    return value


def _non_negative(name: str) -> float:
    raw = _required(name)
    try:
        value = float(raw)
    except ValueError:
        value = math.nan
    if not (math.isfinite(value) and value >= 0):
        raise RuntimeError(f"{name} precisa ser um numero maior ou igual a zero")
    return value
