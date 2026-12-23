from collections.abc import Callable
from datetime import datetime

from domain._shared.unit_of_work import UnitOfWork
from domain.session.session_entity import Session
from domain.session.session_repository import SessionRepository
from domain.session.session_token_vo import SessionToken
from domain.user.errors import EmailAlreadyRegisteredError
from domain.user.user_entity import User
from domain.user.user_repository import UserRepository
from usecase.user.register_user_dto import RegisterUserInput, RegisterUserOutput


class RegisterUserUseCase:
    """Cria um participante e ja inicia a sessao dele."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        users: UserRepository,
        sessions: SessionRepository,
        clock: Callable[[], datetime],
    ) -> None:
        self._unit_of_work = unit_of_work
        self._users = users
        self._sessions = sessions
        self._clock = clock

    def execute(self, data: RegisterUserInput) -> RegisterUserOutput:
        now = self._clock()
        user = User.create(name=data.name, email=data.email, password=data.password, now=now)
        token = SessionToken.generate()

        def work() -> None:
            if self._users.find_by_email(user.email) is not None:
                raise EmailAlreadyRegisteredError
            self._users.save(user)
            self._sessions.save(Session.create(token=token, user_id=user.id, now=now))

        self._unit_of_work.run(work)
        return RegisterUserOutput(session_token=token.value)
