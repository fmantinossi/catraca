from dataclasses import dataclass, field

from domain.user.role_vo import Role


@dataclass(frozen=True, slots=True)
class GetSessionUserInput:
    session_token: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class SessionUserOutput:
    """Identidade, e-mail e papel de quem fez a requisicao."""

    id: str
    name: str
    email: str
    role: Role
