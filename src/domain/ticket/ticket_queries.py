from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from domain._shared.pagination import PageInput, PageOutput
from domain.event.event_id_vo import EventId
from domain.ticket.ticket_id_vo import TicketId
from domain.ticket.ticket_status_vo import TicketStatus
from domain.user.user_id_vo import UserId


@dataclass(frozen=True, slots=True)
class PurchasedTicketView:
    id: str
    code: str
    status: TicketStatus
    price_paid_cents: int
    event_name: str
    event_starts_at: datetime
    event_venue: str


@dataclass(frozen=True, slots=True)
class TicketView:
    id: str
    code: str
    event_id: str
    status: TicketStatus
    checked_in: bool


@dataclass(frozen=True, slots=True)
class EventDashboard:
    """Os seis numeros de R12, todos do mesmo instante."""

    confirmed: int
    pending: int
    # So confirmados: o estornado guarda a marca de check-in, mas nao conta.
    checked_in: int
    available_seats: int
    revenue_cents: int
    refunded: int


class TicketQueries(Protocol):
    def count_occupied(self, event_id: EventId) -> int:
        """Vagas ocupadas (R05). Para decidir uma escrita, chame com o evento ja travado."""
        ...

    def list_by_buyer(
        self, buyer_user_id: UserId, page: PageInput
    ) -> PageOutput[PurchasedTicketView]:
        """Do mais novo para o mais antigo."""
        ...

    def detail(self, ticket_id: TicketId) -> TicketView | None:
        """Ingresso de qualquer comprador e canal de venda."""
        ...

    def event_dashboard(self, event_id: EventId, organizer_id: UserId) -> EventDashboard | None:
        """Vendas de todos os canais. `None` se o evento nao existir ou for de outro."""
        ...
