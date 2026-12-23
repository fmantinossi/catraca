from datetime import datetime
from typing import Self

from domain.user.email_vo import Email
from domain.user.errors import InvalidNameError
from domain.user.hashed_password_vo import HashedPassword
from domain.user.role_vo import Role
from domain.user.user_id_vo import UserId

_MAX_NAME_LENGTH = 120


class User:
    def __init__(
        self,
        user_id: UserId,
        name: str,
        email: Email,
        password: HashedPassword,
        role: Role,
        created_at: datetime,
    ) -> None:
        self._id = user_id
        self._name = name
        self._email = email
        self._password = password
        self._role = role
        self._created_at = created_at

    @classmethod
    def create(
        cls,
        *,
        name: str,
        email: str,
        password: str,
        now: datetime,
        role: Role = Role.PARTICIPANT,
    ) -> Self:
        return cls(
            UserId.generate(),
            _valid_name(name),
            Email.create(email),
            HashedPassword.create(password),
            role,
            now,
        )

    @classmethod
    def restore(
        cls,
        *,
        user_id: str,
        name: str,
        email: str,
        password_hash: str,
        role: str,
        created_at: datetime,
    ) -> Self:
        return cls(
            UserId.create(user_id),
            name,
            Email.restore(email),
            HashedPassword.restore(password_hash),
            Role.create(role),
            created_at,
        )

    def redefine_account(self, *, name: str, password: str, role: Role) -> None:
        """Volta a conta ao estado definido pela seed; id e e-mail nao mudam."""
        self._name = _valid_name(name)
        self._password = HashedPassword.create(password)
        self._role = role

    def has_password(self, raw: str) -> bool:
        return self._password.matches(raw)

    @property
    def id(self) -> UserId:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def email(self) -> Email:
        return self._email

    @property
    def password(self) -> HashedPassword:
        return self._password

    @property
    def role(self) -> Role:
        return self._role

    @property
    def created_at(self) -> datetime:
        return self._created_at


def _valid_name(raw: str) -> str:
    name = raw.strip()
    if not name or len(name) > _MAX_NAME_LENGTH or not name.isprintable():
        raise InvalidNameError
    return name
