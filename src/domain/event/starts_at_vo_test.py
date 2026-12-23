from datetime import UTC, datetime

import pytest

from domain.event.errors import InvalidStartsAtError
from domain.event.starts_at_vo import StartsAt


@pytest.mark.parametrize("raw", ["2030-01-10T21:30", "2030-01-10T21:30:00"])
def test_typed_time_is_sao_paulo_time(raw: str) -> None:
    assert StartsAt.create(raw).value == datetime(2030, 1, 11, 0, 30, tzinfo=UTC)


@pytest.mark.parametrize(
    "raw",
    ["", "amanhã", "2030-01-10", "2030-02-30T20:00", "2030-01-10T25:00", "2030-01-10T21:30Z",
     "10/01/2030 21:30", "9999-12-31T23:59", "0000-01-01T00:00"],
)  # fmt: skip
def test_malformed_or_impossible_date_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidStartsAtError):
        StartsAt.create(raw)
