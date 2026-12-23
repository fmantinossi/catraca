from typing import Protocol

from domain.user.email_vo import Email
from domain.user.user_entity import User
from domain.user.user_id_vo import UserId


class UserRepository(Protocol):
    def find_by_id(self, user_id: UserId) -> User | None: ...

    def find_by_email(self, email: Email) -> User | None: ...

    def save(self, user: User) -> None:
        """Upsert por id. E-mail de outro usuario: EmailAlreadyRegisteredError."""
        ...

    def delete(self, user_id: UserId) -> None: ...
