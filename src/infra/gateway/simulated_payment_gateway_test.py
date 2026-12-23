from datetime import UTC, datetime, timedelta

import pytest

from domain.payment.card_number_vo import CardNumber
from domain.payment.charge_entity import Charge
from domain.ticket.ticket_id_vo import TicketId
from infra.gateway.simulated_payment_gateway import SimulatedPaymentGateway

NOW = datetime(2030, 1, 1, tzinfo=UTC)


def _charge(gateway: SimulatedPaymentGateway, last_four: str) -> Charge:
    return gateway.request_charge(
        TicketId.generate(), CardNumber.create(f"400000000000{last_four}"), NOW
    )


@pytest.mark.parametrize(
    ("last_four", "outcome", "shortest", "longest"),
    [
        ("0001", "approved", 2, 4),
        ("0002", "declined", 2, 4),
        ("0003", "approved", 31, 38),
        ("0004", "declined", 31, 38),
        ("9999", "declined", 2, 4),
        ("1000", "declined", 2, 4),
    ],
)
def test_last_digits_decide_the_answer_and_the_delay(
    last_four: str, outcome: str, shortest: int, longest: int
) -> None:
    charges = [_charge(SimulatedPaymentGateway(1), last_four) for _ in range(200)]
    delays = {charge.due_at - NOW for charge in charges}

    assert {charge.outcome.value for charge in charges} == {outcome}
    assert timedelta(seconds=shortest) <= min(delays) < max(delays) <= timedelta(seconds=longest)


def test_scale_shortens_the_delay() -> None:
    gateway = SimulatedPaymentGateway(0.1, draw=lambda shortest, longest: longest)

    assert _charge(gateway, "0001").due_at == NOW + timedelta(seconds=0.4)
