from dataclasses import dataclass, field

from domain.user.role_vo import Role


@dataclass(frozen=True, slots=True)
class AuthenticateUserInput:
    email: str
    password: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class AuthenticateUserOutput:
    session_token: str = field(repr=False)
    role: Role
