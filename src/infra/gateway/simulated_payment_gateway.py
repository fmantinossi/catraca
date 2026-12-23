"""Gateway simulado: o final do cartao decide a resposta e a demora."""

import random
from collections.abc import Callable
from datetime import datetime, timedelta

from domain.payment.card_number_vo import CardNumber
from domain.payment.charge_entity import Charge
from domain.payment.charge_outcome_vo import ChargeOutcome
from domain.ticket.ticket_id_vo import TicketId

# Segundos desde a compra. O brief da 2 a 5 e 30 a 40: a sobra no fim e do worker.
_FAST = (2.0, 4.0)
_SLOW = (31.0, 38.0)
_BY_LAST_FOUR = {
    "0001": (ChargeOutcome.APPROVED, _FAST),
    "0002": (ChargeOutcome.DECLINED, _FAST),
    "0003": (ChargeOutcome.APPROVED, _SLOW),
    "0004": (ChargeOutcome.DECLINED, _SLOW),
}
_ANY_OTHER = (ChargeOutcome.DECLINED, _FAST)


class SimulatedPaymentGateway:
    """`delay_scale` multiplica a demora; diferente de 1, so em testes."""

    def __init__(
        self, delay_scale: float, draw: Callable[[float, float], float] = random.uniform
    ) -> None:
        self._delay_scale = delay_scale
        self._draw = draw

    def request_charge(self, ticket_id: TicketId, card: CardNumber, now: datetime) -> Charge:
        outcome, (shortest, longest) = _BY_LAST_FOUR.get(card.last_four, _ANY_OTHER)
        delay = timedelta(seconds=self._draw(shortest, longest) * self._delay_scale)
        return Charge.create(ticket_id=ticket_id, outcome=outcome, due_at=now + delay)
