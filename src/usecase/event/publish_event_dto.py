from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PublishEventInput:
    actor_id: str
    event_id: str
