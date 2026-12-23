"""Conexao da transacao corrente. Todo repositorio e query passa por aqui."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import Connection, Engine

_current: ContextVar[Connection | None] = ContextVar("current_connection", default=None)


@contextmanager
def current_connection(engine: Engine) -> Iterator[Connection]:
    """Entrega a conexao do UnitOfWork em curso ou, fora dele, uma transacao curta propria."""
    active = _current.get()
    if active is not None:
        yield active
        return
    with engine.begin() as connection:
        yield connection


@contextmanager
def transaction(engine: Engine) -> Iterator[None]:
    """Abre a transacao corrente. Aninhada, participa da transacao externa."""
    if _current.get() is not None:
        yield
        return
    with engine.begin() as connection:
        token = _current.set(connection)
        try:
            yield
        finally:
            _current.reset(token)
