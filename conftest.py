"""Fixtures comuns. Usam o Postgres real de DATABASE_URL; sem ele o teste falha, nao e pulado."""

from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from config.env import Config, load_config
from infra.persistence.database import build_engine
from main import build_app


@pytest.fixture(scope="session")
def config() -> Config:
    return load_config()


@pytest.fixture(scope="session")
def engine(config: Config) -> Iterator[Engine]:
    """Banco migrado pelas mesmas migrations do produto."""
    command.upgrade(AlembicConfig("alembic.ini"), "heads")
    engine = build_engine(config.database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def client(config: Config, engine: Engine) -> TestClient:
    return TestClient(build_app(config), follow_redirects=False)


def pytest_sessionfinish(session: pytest.Session) -> None:
    """Teste pulado reprova o gate: um ambiente incompleto nao pode passar por verde."""
    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    if reporter is not None and reporter.stats.get("skipped"):
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
