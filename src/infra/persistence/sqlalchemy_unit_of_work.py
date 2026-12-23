from collections.abc import Callable

from sqlalchemy import Engine

from infra.persistence.transaction_context import transaction


class SqlAlchemyUnitOfWork:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def run[T](self, work: Callable[[], T]) -> T:
        with transaction(self._engine):
            return work()
