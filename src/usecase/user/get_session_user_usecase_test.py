import hashlib
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest

from domain.user.errors import InvalidCredentialsError
from domain.user.role_vo import Role
from domain.user.user_entity import User
from infra.repository.session.session_in_memory_repository import SessionInMemoryRepository
from infra.repository.user.user_in_memory_repository import UserInMemoryRepository
from usecase.user.authenticate_user_dto import AuthenticateUserInput
from usecase.user.authenticate_user_usecase import AuthenticateUserUseCase
from usecase.user.end_session_dto import EndSessionInput
from usecase.user.end_session_usecase import EndSessionUseCase
from usecase.user.get_session_user_dto import GetSessionUserInput, SessionUserOutput
from usecase.user.get_session_user_usecase import GetSessionUserUseCase


class Scenario:
    """Uma organizadora cadastrada e um relogio que o teste adianta."""

    def __init__(self) -> None:
        self.now = datetime(2030, 1, 1, tzinfo=UTC)
        self.user = User.create(
            name="Ana", email="ana@x.com", password="segredo123", now=self.now, role=Role.ORGANIZER
        )
        users = UserInMemoryRepository()
        users.save(self.user)
        sessions = SessionInMemoryRepository()
        self._authenticate = AuthenticateUserUseCase(users, sessions, lambda: self.now)
        self._get_session_user = GetSessionUserUseCase(users, sessions, lambda: self.now)
        self._end_session = EndSessionUseCase(sessions)

    def login(self, email: str = "ana@x.com", password: str = "segredo123") -> str:
        output = self._authenticate.execute(AuthenticateUserInput(email, password))
        return output.session_token

    def identify(self, token: str) -> SessionUserOutput | None:
        return self._get_session_user.execute(GetSessionUserInput(token))

    def logout(self, token: str) -> None:
        self._end_session.execute(EndSessionInput(token))


def test_session_identifies_the_user_until_it_ends() -> None:
    scenario = Scenario()
    token = scenario.login()

    assert scenario.identify(token) == SessionUserOutput(
        id=scenario.user.id.value, name="Ana", email="ana@x.com", role=Role.ORGANIZER
    )

    scenario.logout(token)
    assert scenario.identify(token) is None


def test_session_lasts_seven_days() -> None:
    scenario = Scenario()
    token = scenario.login()

    scenario.now += timedelta(days=7) - timedelta(seconds=1)
    assert scenario.identify(token) is not None

    scenario.now += timedelta(seconds=1)
    assert scenario.identify(token) is None


def test_unknown_token_identifies_nobody() -> None:
    assert Scenario().identify("inventado") is None


@pytest.mark.parametrize(
    ("email", "password"),
    [("ana@x.com", "errada123"), ("outra@x.com", "segredo123"), ("nao-e-email", "segredo123")],
)
def test_wrong_credentials_always_give_the_same_error(email: str, password: str) -> None:
    with pytest.raises(InvalidCredentialsError):
        Scenario().login(email, password)


@pytest.mark.parametrize("email", ["ana@x.com", "outra@x.com", "nao-e-email"])
def test_wrong_credentials_cost_one_password_check_with_or_without_account(email: str) -> None:
    scenario = Scenario()

    with (
        patch("hashlib.scrypt", wraps=hashlib.scrypt) as scrypt,
        pytest.raises(InvalidCredentialsError),
    ):
        scenario.login(email, "errada123")

    assert scrypt.call_count == 1
