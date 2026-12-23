"""Composicao: dependencias comuns a todas as features (web, seed e worker)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import Engine

from config.env import Config
from domain._shared.unit_of_work import UnitOfWork
from infra.http.views import Views
from infra.persistence.database import build_engine
from infra.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork

_TEMPLATES = Path(__file__).parent.parent / "templates"


@dataclass(frozen=True, slots=True)
class Shared:
    config: Config
    engine: Engine
    unit_of_work: UnitOfWork
    clock: Callable[[], datetime]
    views: Views


def build_shared(config: Config) -> Shared:
    engine = build_engine(config.database_url)
    return Shared(
        config=config,
        engine=engine,
        unit_of_work=SqlAlchemyUnitOfWork(engine),
        clock=lambda: datetime.now(UTC),
        views=Views(_TEMPLATES),
    )
