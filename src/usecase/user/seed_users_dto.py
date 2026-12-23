from dataclasses import dataclass, field

from domain.user.role_vo import Role


@dataclass(frozen=True, slots=True)
class SeedUser:
    name: str
    email: str
    password: str = field(repr=False)
    role: Role


@dataclass(frozen=True, slots=True)
class SeedUsersInput:
    users: tuple[SeedUser, ...]
