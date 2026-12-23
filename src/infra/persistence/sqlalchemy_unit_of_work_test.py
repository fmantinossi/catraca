import pytest
from sqlalchemy import Connection, Engine, text

from infra.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from infra.persistence.transaction_context import current_connection


def _transaction_id(connection: Connection) -> int:
    return int(connection.execute(text("SELECT txid_current()")).scalar_one())


def test_repositories_share_the_transaction_of_the_unit_of_work(engine: Engine) -> None:
    def work() -> tuple[int, int]:
        with current_connection(engine) as first:
            first_id = _transaction_id(first)
        with current_connection(engine) as second:
            return first_id, _transaction_id(second)

    unit_of_work = SqlAlchemyUnitOfWork(engine)
    first_id, second_id = unit_of_work.run(lambda: unit_of_work.run(work))

    assert first_id == second_id


def test_failure_rolls_everything_back(engine: Engine) -> None:
    def work() -> None:
        with current_connection(engine) as connection:
            connection.execute(text("CREATE TABLE rolled_back (id int)"))
        raise RuntimeError("falha no meio")

    with pytest.raises(RuntimeError):
        SqlAlchemyUnitOfWork(engine).run(work)

    with current_connection(engine) as connection:
        assert connection.execute(text("SELECT to_regclass('rolled_back')")).scalar() is None
