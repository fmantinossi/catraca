from collections.abc import Callable
from datetime import datetime

from domain.session.session_entity import Session
from domain.session.session_repository import SessionRepository
from domain.session.session_token_vo import SessionToken
from domain.user.email_vo import Email
from domain.user.errors import InvalidCredentialsError, InvalidEmailError
from domain.user.user_repository import UserRepository
from usecase.user.authenticate_user_dto import AuthenticateUserInput, AuthenticateUserOutput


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
        try:
            email = Email.create(data.email)
        except InvalidEmailError:
            # No login, e-mail mal formado e so mais uma credencial errada.
            raise InvalidCredentialsError from None
        user = self._users.find_by_email(email)
        if user is None or not user.has_password(data.password):
            raise InvalidCredentialsError
        token = SessionToken.generate()
        self._sessions.save(Session.create(token=token, user_id=user.id, now=self._clock()))
        return AuthenticateUserOutput(session_token=token.value, role=user.role)
