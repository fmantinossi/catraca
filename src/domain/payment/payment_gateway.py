from datetime import datetime
from typing import Protocol

from domain.payment.card_number_vo import CardNumber
from domain.payment.charge_entity import Charge
from domain.ticket.ticket_id_vo import TicketId


class PaymentGateway(Protocol):
    def request_charge(self, ticket_id: TicketId, card: CardNumber, now: datetime) -> Charge:
        """Pede a cobranca sem esperar a resposta: ela vale a partir de `due_at`."""
        ...
