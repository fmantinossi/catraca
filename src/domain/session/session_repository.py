from typing import Protocol

from domain.session.session_entity import Session


class SessionRepository(Protocol):
    """A identidade da sessao e o hash do token."""

    def find_by_id(self, token_hash: str) -> Session | None: ...

    def save(self, session: Session) -> None: ...

    def delete(self, token_hash: str) -> None: ...
