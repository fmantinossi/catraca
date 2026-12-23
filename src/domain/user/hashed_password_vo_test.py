import pytest

from domain.user.errors import WeakPasswordError
from domain.user.hashed_password_vo import HashedPassword


def test_only_the_original_password_matches() -> None:
    hashed = HashedPassword.create("segredo-é-1")

    assert HashedPassword.restore(hashed.value).matches("segredo-é-1")
    assert not hashed.matches("segredo-é-2")


def test_same_password_gets_a_different_salt_for_each_user() -> None:
    assert HashedPassword.create("catraca123") != HashedPassword.create("catraca123")


def test_password_needs_eight_characters() -> None:
    HashedPassword.create("12345678")
    with pytest.raises(WeakPasswordError):
        HashedPassword.create("1234567")
