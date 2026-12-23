from domain.session.session_repository import SessionRepository
from domain.session.session_token_vo import SessionToken
from usecase.user.end_session_dto import EndSessionInput


class EndSessionUseCase:
    def __init__(self, sessions: SessionRepository) -> None:
        self._sessions = sessions

    def execute(self, data: EndSessionInput) -> None:
        self._sessions.delete(SessionToken.create(data.session_token).hash)
