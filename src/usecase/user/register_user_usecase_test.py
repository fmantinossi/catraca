from datetime import UTC, datetime

import pytest

from domain.session.session_token_vo import SessionToken
from domain.user.email_vo import Email
from domain.user.errors import EmailAlreadyRegisteredError, WeakPasswordError
from domain.user.role_vo import Role
from infra.persistence.in_memory_unit_of_work import InMemoryUnitOfWork
from infra.repository.session.session_in_memory_repository import SessionInMemoryRepository
from infra.repository.user.user_in_memory_repository import UserInMemoryRepository
from usecase.user.register_user_dto import RegisterUserInput
from usecase.user.register_user_usecase import RegisterUserUseCase

ANA = RegisterUserInput(name="Ana", email="ana@x.com", password="segredo123")


class Scenario:
    def __init__(self) -> None:
        self.users = UserInMemoryRepository()
        self.sessions = SessionInMemoryRepository()
        self.register = RegisterUserUseCase(
            InMemoryUnitOfWork(),
            self.users,
            self.sessions,
            lambda: datetime(2030, 1, 1, tzinfo=UTC),
        )


def test_creates_a_participant_with_an_active_session() -> None:
    scenario = Scenario()

    output = scenario.register.execute(ANA)

    user = scenario.users.find_by_email(Email.create("ana@x.com"))
    session = scenario.sessions.find_by_id(SessionToken.create(output.session_token).hash)
    assert user is not None and session is not None
    assert user.role is Role.PARTICIPANT
    assert session.user_id == user.id


def test_email_in_another_case_is_already_registered() -> None:
    scenario = Scenario()
    scenario.register.execute(ANA)

    with pytest.raises(EmailAlreadyRegisteredError):
        scenario.register.execute(RegisterUserInput("Outra", "ANA@X.com", "segredo456"))


def test_invalid_data_creates_nothing() -> None:
    scenario = Scenario()

    with pytest.raises(WeakPasswordError):
        scenario.register.execute(RegisterUserInput("Ana", "ana@x.com", "curta"))

    assert scenario.users.find_by_email(Email.create("ana@x.com")) is None
