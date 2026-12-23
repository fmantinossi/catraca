from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GetManagedEventInput:
    actor_id: str
    event_id: str
