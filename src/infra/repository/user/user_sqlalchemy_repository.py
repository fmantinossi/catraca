from sqlalchemy import ColumnElement, Engine, delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from domain.user.email_vo import Email
from domain.user.errors import EmailAlreadyRegisteredError
from domain.user.user_entity import User
from domain.user.user_id_vo import UserId
from infra.persistence.transaction_context import current_connection
from infra.persistence.user_tables import users
from infra.repository.user.user_mapper import UserMapper


class UserSqlAlchemyRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def find_by_id(self, user_id: UserId) -> User | None:
        return self._find(users.c.id == user_id.value)

    def find_by_email(self, email: Email) -> User | None:
        return self._find(users.c.email == email.value)

    def save(self, user: User) -> None:
        row = UserMapper.to_row(user)
        statement = insert(users).values(row).on_conflict_do_update(index_elements=["id"], set_=row)
        try:
            with current_connection(self._engine) as connection:
                connection.execute(statement)
        except IntegrityError as error:
            # Dois cadastros simultaneos passam pela consulta previa; o indice unico decide.
            if "uq_users_email" in str(error.orig):
                raise EmailAlreadyRegisteredError from error
            raise

    def delete(self, user_id: UserId) -> None:
        with current_connection(self._engine) as connection:
            connection.execute(delete(users).where(users.c.id == user_id.value))

    def _find(self, condition: ColumnElement[bool]) -> User | None:
        with current_connection(self._engine) as connection:
            row = connection.execute(select(users).where(condition)).mappings().one_or_none()
        return None if row is None else UserMapper.to_domain(row)
