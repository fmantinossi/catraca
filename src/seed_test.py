from sqlalchemy import Engine, select

from config.env import Config
from domain.user.email_vo import Email
from domain.user.role_vo import Role
from infra.persistence.user_tables import users
from infra.repository.user.user_sqlalchemy_repository import UserSqlAlchemyRepository
from seed import run_seed


def _ids(database: Engine) -> set[str]:
    with database.connect() as connection:
        return set(connection.scalars(select(users.c.id)))


def test_running_twice_keeps_the_same_accounts(config: Config, database: Engine) -> None:
    run_seed(config)
    first = _ids(database)
    run_seed(config)

    assert len(first) == 3
    assert _ids(database) == first


def test_seeded_accounts_have_the_documented_credentials(
    config: Config, database: Engine
) -> None:
    run_seed(config)

    repository = UserSqlAlchemyRepository(database)
    for email, role in {
        "organizador.a@catraca.test": Role.ORGANIZER,
        "organizador.b@catraca.test": Role.ORGANIZER,
        "participante@catraca.test": Role.PARTICIPANT,
    }.items():
        user = repository.find_by_email(Email.create(email))
        assert user is not None
        assert user.role is role
        assert user.has_password("catraca123")
