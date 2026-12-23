import pytest

from domain.ticket.errors import InvalidTicketCodeError
from domain.ticket.ticket_code_vo import TicketCode


def test_generated_codes_are_valid_and_do_not_repeat() -> None:
    codes = {TicketCode.generate().value for _ in range(2_000)}

    assert len(codes) == 2_000
    for code in codes:
        assert TicketCode.create(code).value == code
        assert not set(code) & set("0O1IL")


def test_typed_code_ignores_case_and_surrounding_spaces() -> None:
    assert TicketCode.create("  abcd2345\n") == TicketCode.restore("ABCD2345")


@pytest.mark.parametrize("raw", ["", "ABCD234", "ABCD23456", "ABCD234O", "ABCD 234", "ÁBCD2345"])
def test_impossible_code_is_refused_with_the_check_in_message(raw: str) -> None:
    with pytest.raises(InvalidTicketCodeError, match="Ingresso inválido para este evento"):
        TicketCode.create(raw)
