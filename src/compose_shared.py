"""Composicao: dependencias comuns a todas as features (web, seed e worker)."""

from dataclasses import dataclass

from sqlalchemy import Engine

from config.env import Config
from infra.persistence.database import build_engine


@dataclass(frozen=True, slots=True)
class Shared:
    engine: Engine


def build_shared(config: Config) -> Shared:
    return Shared(engine=build_engine(config.database_url))
