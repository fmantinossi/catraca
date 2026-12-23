from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CreateEventInput:
    """Os valores do evento chegam como digitados; o dominio os interpreta e valida."""

    actor_id: str
    name: str
    starts_at: str
    venue: str
    capacity: str
    price: str


@dataclass(frozen=True, slots=True)
class CreateEventOutput:
    event_id: str
