from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from domain._shared.pagination import PageInput, PageOutput
from domain.event.event_id_vo import EventId
from domain.event.event_status_vo import EventStatus
from domain.user.user_id_vo import UserId


@dataclass(frozen=True, slots=True)
class EventView:
    id: str
    organizer_id: str
    name: str
    starts_at: datetime
    venue: str
    capacity: int
    price_cents: int
    status: EventStatus
    # R05: lotacao menos pendentes e confirmados; zero em evento cancelado.
    available_seats: int


class EventQueries(Protocol):
    def list_by_organizer(self, organizer_id: UserId, page: PageInput) -> PageOutput[EventView]:
        """Do mais novo para o mais antigo, em qualquer estado."""
        ...

    def list_on_sale(self, now: datetime, page: PageInput) -> PageOutput[EventView]:
        """Os eventos a venda em `now` (Event.is_on_sale), por data de inicio."""
        ...

    def detail_for_organizer(
        self, event_id: EventId, organizer_id: UserId
    ) -> EventView | None: ...

    def on_sale_detail(self, event_id: EventId, now: datetime) -> EventView | None: ...
