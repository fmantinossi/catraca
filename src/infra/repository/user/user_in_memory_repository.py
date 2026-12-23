from domain.user.email_vo import Email
from domain.user.errors import EmailAlreadyRegisteredError
from domain.user.user_entity import User
from domain.user.user_id_vo import UserId


class UserInMemoryRepository:
    def __init__(self) -> None:
        self._users: dict[UserId, User] = {}

    def find_by_id(self, user_id: UserId) -> User | None:
        return self._users.get(user_id)

    def find_by_email(self, email: Email) -> User | None:
        return next((user for user in self._users.values() if user.email == email), None)

    def save(self, user: User) -> None:
        owner = self.find_by_email(user.email)
        if owner is not None and owner.id != user.id:
            raise EmailAlreadyRegisteredError
        self._users[user.id] = user

    def delete(self, user_id: UserId) -> None:
        self._users.pop(user_id, None)
