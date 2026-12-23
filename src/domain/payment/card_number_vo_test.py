import pytest

from domain.payment.card_number_vo import CardNumber
from domain.payment.errors import InvalidCardNumberError


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "123",
        "4" * 15,
        "4" * 17,
        "400000000000000a",
        "4000 0000 0000 0001",
        "4000000000000001\n",
        "٤" * 16,
    ],
)
def test_anything_but_sixteen_digits_is_refused(raw: str) -> None:
    with pytest.raises(InvalidCardNumberError, match="O cartão precisa ter 16 dígitos"):
        CardNumber.create(raw)


def test_number_does_not_leak_when_printed() -> None:
    card = CardNumber.create("4111222233330001")

    assert card.last_four == "0001"
    assert "4111" not in f"{card} {card!r}"
