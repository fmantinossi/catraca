import pytest

from domain._shared.errors import InvalidIdError
from domain._shared.id_vo import Id


def test_generated_id_is_accepted_back() -> None:
    generated = Id.generate()

    assert Id.create(generated.value) == generated
    assert Id.create(generated.value.upper()) == generated


@pytest.mark.parametrize("raw", ["", "abc", "{8a4c0c62-6b0e-4a53-9d43-0c3a3e1f2a11}", "\x00"])
def test_malformed_id_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidIdError):
        Id.create(raw)
