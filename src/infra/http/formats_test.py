from datetime import UTC, datetime

import pytest

from domain.event.price_vo import Price
from domain.event.starts_at_vo import StartsAt
from infra.http.formats import brl, date_time, date_time_input, price_input


@pytest.mark.parametrize(
    ("cents", "expected"),
    [(0, "R$ 0,00"), (5, "R$ 0,05"), (35_000, "R$ 350,00"), (123_456_789, "R$ 1.234.567,89")],
)
def test_money_in_reais(cents: int, expected: str) -> None:
    assert brl(cents) == expected


def test_dates_are_shown_in_sao_paulo() -> None:
    assert date_time(datetime(2030, 1, 11, 0, 30, tzinfo=UTC)) == "10/01/2030 às 21:30"


def test_form_values_are_read_back_unchanged() -> None:
    starts_at = datetime(2030, 1, 11, 0, 30, tzinfo=UTC)

    assert StartsAt.create(date_time_input(starts_at)).value == starts_at
    assert Price.create(price_input(123_405)).cents == 123_405
