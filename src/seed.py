"""Raiz de composicao da seed. Executada por scripts/start.sh; repetir e seguro."""

from compose_shared import build_shared
from config.env import Config, load_config
from domain.user.role_vo import Role
from infra.repository.user.user_sqlalchemy_repository import UserSqlAlchemyRepository
from usecase.user.seed_users_dto import SeedUser, SeedUsersInput
from usecase.user.seed_users_usecase import SeedUsersUseCase

PASSWORD = "catraca123"
USERS = (
    SeedUser("Organizador A", "organizador.a@catraca.test", PASSWORD, Role.ORGANIZER),
    SeedUser("Organizador B", "organizador.b@catraca.test", PASSWORD, Role.ORGANIZER),
    SeedUser("Participante", "participante@catraca.test", PASSWORD, Role.PARTICIPANT),
)


def run_seed(config: Config) -> None:
    shared = build_shared(config)
    seed_users = SeedUsersUseCase(
        shared.unit_of_work, UserSqlAlchemyRepository(shared.engine), shared.clock
    )
    seed_users.execute(SeedUsersInput(USERS))
    shared.engine.dispose()


if __name__ == "__main__":
    run_seed(load_config())
