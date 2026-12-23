from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class EndSessionInput:
    session_token: str = field(repr=False)
