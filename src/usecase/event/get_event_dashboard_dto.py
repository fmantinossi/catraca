from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GetEventDashboardInput:
    actor_id: str
    event_id: str
