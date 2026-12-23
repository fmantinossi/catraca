from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class RegisterUserInput:
    name: str
    email: str
    password: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class RegisterUserOutput:
    session_token: str = field(repr=False)
