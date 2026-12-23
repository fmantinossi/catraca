"""Fixtures comuns. Usam o Postgres real de DATABASE_URL; sem ele o teste falha, nao e pulado."""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from config.env import Config, load_config
from domain.event.event_entity import Event
from domain.user.role_vo import Role
from domain.user.user_entity import User
from infra.persistence.database import build_engine
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.user.user_sqlalchemy_repository import UserSqlAlchemyRepository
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
def database(engine: Engine) -> Engine:
    """Banco migrado e vazio. Limpa toda tabela que existir: feature nova nao mexe aqui."""
    with engine.begin() as connection:
        tables = connection.scalars(
            text(
                "SELECT quote_ident(tablename) FROM pg_tables"
                " WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
            )
        ).all()
        connection.execute(text(f"TRUNCATE {', '.join(tables)} CASCADE"))
    return engine


@pytest.fixture
def publish_event(database: Engine) -> Callable[[int], Event]:
    """`publish_event(5)` grava um evento novo, a venda, com lotacao 5 e preco de R$ 100,00."""
    now = datetime.now(UTC)
    owner = User.create(
        name="Dono", email="dono@x.com", password="segredo123", now=now, role=Role.ORGANIZER
    )
    UserSqlAlchemyRepository(database).save(owner)

    def publish(capacity: int) -> Event:
        event = Event.create(
            organizer_id=owner.id,
            name="Show",
            starts_at="2090-02-01T20:00",
            venue="Bar",
            capacity=str(capacity),
            price="100",
            now=now,
        )
        event.publish(now)
        EventSqlAlchemyRepository(database).save(event)
        return event

    return publish


@pytest.fixture
def client(config: Config, database: Engine) -> TestClient:
    return TestClient(build_app(config), follow_redirects=False)


def pytest_sessionfinish(session: pytest.Session) -> None:
    """Teste pulado reprova o gate: um ambiente incompleto nao pode passar por verde."""
    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    if reporter is not None and reporter.stats.get("skipped"):
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
