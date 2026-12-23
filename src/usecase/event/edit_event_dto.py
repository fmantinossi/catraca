from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EditEventInput:
    """Os valores do evento chegam como digitados; o dominio os interpreta e valida."""

    actor_id: str
    event_id: str
    name: str
    starts_at: str
    venue: str
    capacity: str
    price: str
