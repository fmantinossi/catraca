from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GetStorefrontEventInput:
    event_id: str
