from domain.session.session_entity import Session


class SessionInMemoryRepository:
    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}

    def find_by_id(self, token_hash: str) -> Session | None:
        return self._sessions.get(token_hash)

    def save(self, session: Session) -> None:
        self._sessions[session.token_hash] = session

    def delete(self, token_hash: str) -> None:
        self._sessions.pop(token_hash, None)
