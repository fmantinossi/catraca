import pytest

from domain.event.capacity_vo import Capacity
from domain.event.errors import InvalidCapacityError


@pytest.mark.parametrize(("raw", "value"), [("1", 1), (" 100 ", 100), ("1000000", 1_000_000)])
def test_whole_number_within_the_limits(raw: str, value: int) -> None:
    assert Capacity.create(raw).value == value


@pytest.mark.parametrize(
    "raw", ["", "0", "-1", "1,5", "1.5", "1e3", "dez", "1000001", "9" * 5000, "٣"]
)
def test_anything_else_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidCapacityError):
        Capacity.create(raw)
