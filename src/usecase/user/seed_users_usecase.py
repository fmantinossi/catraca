from collections.abc import Callable
from datetime import datetime

from domain._shared.unit_of_work import UnitOfWork
from domain.user.email_vo import Email
from domain.user.user_entity import User
from domain.user.user_repository import UserRepository
from usecase.user.seed_users_dto import SeedUser, SeedUsersInput


class SeedUsersUseCase:
    """Upsert por e-mail: repetir deixa as mesmas contas, com a senha e o papel da seed."""

    def __init__(
        self, unit_of_work: UnitOfWork, users: UserRepository, clock: Callable[[], datetime]
    ) -> None:
        self._unit_of_work = unit_of_work
        self._users = users
        self._clock = clock

    def execute(self, data: SeedUsersInput) -> None:
        def work() -> None:
            for seed in data.users:
                self._users.save(self._apply(seed))

        self._unit_of_work.run(work)

    def _apply(self, seed: SeedUser) -> User:
        user = self._users.find_by_email(Email.create(seed.email))
        if user is None:
            return User.create(
                name=seed.name,
                email=seed.email,
                password=seed.password,
                role=seed.role,
                now=self._clock(),
            )
        user.redefine_account(name=seed.name, password=seed.password, role=seed.role)
        return user
