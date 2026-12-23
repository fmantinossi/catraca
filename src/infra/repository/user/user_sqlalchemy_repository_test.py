from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import pytest
from sqlalchemy import Engine

from domain.session.session_entity import Session
from domain.session.session_token_vo import SessionToken
from domain.user.errors import EmailAlreadyRegisteredError
from domain.user.role_vo import Role
from domain.user.user_entity import User
from infra.repository.session.session_sqlalchemy_repository import SessionSqlAlchemyRepository
from infra.repository.user.user_sqlalchemy_repository import UserSqlAlchemyRepository

NOW = datetime(2030, 1, 1, tzinfo=UTC)


def _user(email: str = "ana@x.com") -> User:
    return User.create(name="Ana", email=email, password="segredo123", now=NOW)


def test_user_survives_the_round_trip_and_updates(database: Engine) -> None:
    repository = UserSqlAlchemyRepository(database)
    user = _user()
    repository.save(user)
    user.redefine_account(name="Ana Maria", password="outra-senha", role=Role.ORGANIZER)
    repository.save(user)

    found = repository.find_by_id(user.id)

    assert found is not None
    assert (found.id, found.name, found.role) == (user.id, "Ana Maria", Role.ORGANIZER)
    assert found.has_password("outra-senha")
    assert found.created_at == NOW

    repository.delete(user.id)
    assert repository.find_by_email(user.email) is None


def test_simultaneous_registrations_keep_a_single_account(database: Engine) -> None:
    repository = UserSqlAlchemyRepository(database)

    def attempt(user: User) -> bool:
        try:
            repository.save(user)
        except EmailAlreadyRegisteredError:
            return False
        return True

    with ThreadPoolExecutor(8) as pool:
        saved = list(pool.map(attempt, [_user() for _ in range(8)]))

    assert saved.count(True) == 1


def test_session_round_trip(database: Engine) -> None:
    user = _user()
    UserSqlAlchemyRepository(database).save(user)
    sessions = SessionSqlAlchemyRepository(database)
    session = Session.create(token=SessionToken.generate(), user_id=user.id, now=NOW)
    sessions.save(session)

    found = sessions.find_by_id(session.token_hash)
    assert found is not None
    assert (found.user_id, found.expires_at) == (user.id, session.expires_at)

    sessions.delete(session.token_hash)
    assert sessions.find_by_id(session.token_hash) is None


def test_email_of_another_user_is_rejected(database: Engine) -> None:
    repository = UserSqlAlchemyRepository(database)
    repository.save(_user())

    with pytest.raises(EmailAlreadyRegisteredError):
        repository.save(_user())
