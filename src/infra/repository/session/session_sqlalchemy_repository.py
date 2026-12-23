from sqlalchemy import Engine, delete, select
from sqlalchemy.dialects.postgresql import insert

from domain.session.session_entity import Session
from infra.persistence.transaction_context import current_connection
from infra.persistence.user_tables import sessions


class SessionSqlAlchemyRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def find_by_id(self, token_hash: str) -> Session | None:
        with current_connection(self._engine) as connection:
            row = connection.execute(
                select(sessions).where(sessions.c.token_hash == token_hash)
            ).one_or_none()
        if row is None:
            return None
        return Session.restore(
            token_hash=row.token_hash, user_id=row.user_id, expires_at=row.expires_at
        )

    def save(self, session: Session) -> None:
        row = {
            "token_hash": session.token_hash,
            "user_id": session.user_id.value,
            "expires_at": session.expires_at,
        }
        statement = (
            insert(sessions)
            .values(row)
            .on_conflict_do_update(index_elements=["token_hash"], set_=row)
        )
        with current_connection(self._engine) as connection:
            connection.execute(statement)

    def delete(self, token_hash: str) -> None:
        with current_connection(self._engine) as connection:
            connection.execute(delete(sessions).where(sessions.c.token_hash == token_hash))
