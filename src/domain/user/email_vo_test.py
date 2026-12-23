import pytest

from domain.user.email_vo import Email
from domain.user.errors import InvalidEmailError


def test_email_ignores_case_and_surrounding_spaces() -> None:
    assert Email.create(" Ana.Silva@Exemplo.COM ").value == "ana.silva@exemplo.com"


@pytest.mark.parametrize(
    "raw",
    ["", "ana", "ana@", "@x.com", "ana@x", "a na@x.com", "ana@x..com", "ana@-x.com",
     "ana\x00@x.com", "a" * 250 + "@x.com"],
)  # fmt: skip
def test_malformed_email_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidEmailError):
        Email.create(raw)
