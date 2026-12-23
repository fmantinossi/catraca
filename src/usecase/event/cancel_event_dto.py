from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CancelEventInput:
    actor_id: str
    event_id: str
