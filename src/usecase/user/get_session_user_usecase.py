from collections.abc import Callable
from datetime import datetime

from domain.session.session_repository import SessionRepository
from domain.session.session_token_vo import SessionToken
from domain.user.user_repository import UserRepository
from usecase.user.get_session_user_dto import GetSessionUserInput, SessionUserOutput


class GetSessionUserUseCase:
    """Devolve None para token desconhecido ou sessao vencida."""

    def __init__(
        self,
        users: UserRepository,
        sessions: SessionRepository,
        clock: Callable[[], datetime],
    ) -> None:
        self._users = users
        self._sessions = sessions
        self._clock = clock

    def execute(self, data: GetSessionUserInput) -> SessionUserOutput | None:
        session = self._sessions.find_by_id(SessionToken.create(data.session_token).hash)
        if session is None or session.is_expired(self._clock()):
            return None
        user = self._users.find_by_id(session.user_id)
        if user is None:
            return None
        return SessionUserOutput(
            id=user.id.value, name=user.name, email=user.email.value, role=user.role
        )
