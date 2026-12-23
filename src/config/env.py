"""Unico ponto que le variaveis de ambiente."""

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Config:
    database_url: str


def load_config() -> Config:
    return Config(database_url=_required("DATABASE_URL"))


def _required(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"Variavel de ambiente obrigatoria ausente: {name}")
    return value
