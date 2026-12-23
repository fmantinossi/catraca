import pytest

from domain.event.errors import InvalidPriceError
from domain.event.price_vo import Price


@pytest.mark.parametrize(
    ("raw", "cents"),
    [
        ("100", 10_000),
        ("100,00", 10_000),
        ("100.00", 10_000),
        ("0,01", 1),
        ("0,29", 29),
        ("19,9", 1_990),
        (" 1.234,56 ", 123_456),
        ("1234,56", 123_456),
        ("1.000.000,00", 100_000_000),
    ],
)
def test_text_becomes_whole_cents(raw: str, cents: int) -> None:
    assert Price.create(raw).cents == cents


@pytest.mark.parametrize(
    "raw",
    ["", "0", "0,00", "-1", "-0,01", "10,005", "1.234", "1,234.56", "12.34,56", "1000000,01",
     "1e3", "NaN", "cem", ",50", "9" * 5000],
)  # fmt: skip
def test_invalid_price_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidPriceError):
        Price.create(raw)
