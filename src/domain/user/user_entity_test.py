from datetime import UTC, datetime

import pytest

from domain.user.errors import InvalidNameError
from domain.user.role_vo import Role
from domain.user.user_entity import User

NOW = datetime(2030, 1, 1, tzinfo=UTC)


def _create(name: str) -> User:
    return User.create(name=name, email="ana@x.com", password="segredo123", now=NOW)


def test_new_user_is_a_participant_by_default() -> None:
    user = _create("  Ana  ")

    assert (user.name, user.role) == ("Ana", Role.PARTICIPANT)


@pytest.mark.parametrize("name", ["", "   ", "a" * 121, "Ana\x00"])
def test_invalid_name_is_rejected(name: str) -> None:
    with pytest.raises(InvalidNameError):
        _create(name)
