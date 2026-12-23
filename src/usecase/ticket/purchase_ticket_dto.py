from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class PurchaseTicketInput:
    event_id: str
    card_number: str = field(repr=False)
    buyer_email: str
    # Ausente na venda por parceiro, que nao tem conta de participante.
    buyer_user_id: str | None = None


@dataclass(frozen=True, slots=True)
class PurchaseTicketOutput:
    """O ingresso sempre nasce pendente."""

    ticket_id: str
    code: str
