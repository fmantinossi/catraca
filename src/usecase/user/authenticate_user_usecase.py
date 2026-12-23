import secrets
from collections.abc import Callable
from datetime import datetime

from domain.session.session_entity import Session
from domain.session.session_repository import SessionRepository
from domain.session.session_token_vo import SessionToken
from domain.user.email_vo import Email
from domain.user.errors import InvalidCredentialsError, InvalidEmailError
from domain.user.hashed_password_vo import HashedPassword
from domain.user.user_entity import User
from domain.user.user_repository import UserRepository
from usecase.user.authenticate_user_dto import AuthenticateUserInput, AuthenticateUserOutput

# Sem conta, a senha e conferida contra este hash: o tempo de resposta nao revela se ela existe.
_DECOY_PASSWORD = HashedPassword.create(secrets.token_hex())


class AuthenticateUserUseCase:
    def __init__(
        self,
        users: UserRepository,
        sessions: SessionRepository,
        clock: Callable[[], datetime],
    ) -> None:
        self._users = users
        self._sessions = sessions
        self._clock = clock

    def execute(self, data: AuthenticateUserInput) -> AuthenticateUserOutput:
        user = self._find_user(data.email)
        password = _DECOY_PASSWORD if user is None else user.password
        if not password.matches(data.password) or user is None:
            raise InvalidCredentialsError
        token = SessionToken.generate()
        self._sessions.save(Session.create(token=token, user_id=user.id, now=self._clock()))
        return AuthenticateUserOutput(session_token=token.value, role=user.role)

    def _find_user(self, email: str) -> User | None:
        try:
            return self._users.find_by_email(Email.create(email))
        except InvalidEmailError:
            # No login, e-mail mal formado e so mais uma credencial errada.
            return None
