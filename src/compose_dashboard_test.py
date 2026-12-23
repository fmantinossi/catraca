"""Painel na pagina de gestao: rotulos, valores, estados do evento e acesso."""

import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from config.env import Config
from seed import run_seed

EVENTS = "/organizador/eventos"
A, B, PARTICIPANT = (
    "organizador.a@catraca.test",
    "organizador.b@catraca.test",
    "participante@catraca.test",
)
LABELS = ["Confirmados", "Pendentes", "Check-ins", "Vagas disponíveis", "Receita", "Estornados"]


@pytest.fixture
def seeded(config: Config, client: TestClient) -> TestClient:
    run_seed(config)
    return client


def _login(client: TestClient, email: str) -> None:
    client.cookies.clear()
    response = client.post("/entrar", data={"email": email, "password": "catraca123"})
    assert response.status_code == 303


def _create(client: TestClient, capacity: str = "5") -> str:
    data = {"name": "Show", "starts_at": "2090-05-10T21:30", "venue": "Bar"}
    response = client.post(EVENTS, data={**data, "capacity": capacity, "price": "1234,56"})
    assert response.status_code == 303
    return response.headers["location"]


def _sections(client: TestClient, manage: str) -> list[str]:
    return re.findall(r"<section .*?</section>", client.get(manage).text, re.DOTALL)


def _dashboard(client: TestClient, manage: str) -> list[str]:
    """Os seis valores, na ordem de LABELS, lidos da primeira secao da pagina."""
    first = _sections(client, manage)[0]
    assert ">Painel</h2>" in first
    pairs = re.findall(r"<dt>(.*?)</dt><dd>(.*?)</dd>", first)
    assert [label for label, _ in pairs] == LABELS
    return [value for _, value in pairs]


def test_dashboard_is_the_first_section_in_every_state(
    seeded: TestClient, database: Engine
) -> None:
    _login(seeded, A)
    manage = _create(seeded)
    assert _dashboard(seeded, manage) == ["0", "0", "0", "5", "R$ 0,00", "0"]
    seeded.post(f"{manage}/publicar")
    _login(seeded, PARTICIPANT)
    for _ in range(3):
        bought = seeded.post(
            f"{manage.replace('/organizador', '')}/comprar",
            data={"card_number": "4000000000000001"},
        )
        assert bought.status_code == 303

    _login(seeded, A)
    assert _dashboard(seeded, manage) == ["0", "3", "0", "2", "R$ 0,00", "0"]
    with database.begin() as connection:
        connection.execute(
            text(
                "UPDATE tickets SET status = 'confirmed', checked_in_at = now()"
                " WHERE id IN (SELECT id FROM tickets LIMIT 1)"
            )
        )
    assert _dashboard(seeded, manage) == ["1", "2", "1", "2", "R$ 1.234,56", "0"]
    edited = {"name": "Show", "starts_at": "2090-05-10T21:30", "venue": "Bar"}
    seeded.post(f"{manage}/editar", data={**edited, "capacity": "8", "price": "10"})
    assert _dashboard(seeded, manage) == ["1", "2", "1", "5", "R$ 1.234,56", "0"]

    assert seeded.post(f"{manage}/cancelar").status_code == 303
    assert _dashboard(seeded, manage) == ["0", "0", "0", "0", "R$ 0,00", "1"]


def test_check_in_comes_right_after_the_dashboard(seeded: TestClient, database: Engine) -> None:
    _login(seeded, A)
    manage = _create(seeded)

    def titles() -> list[str]:
        return [re.findall(r"<h2.*?>(.*?)</h2>", part)[0] for part in _sections(seeded, manage)]

    assert titles() == ["Painel", "Check-in", "Publicar", "Editar"]
    seeded.post(f"{manage}/publicar")
    assert titles() == ["Painel", "Check-in", "Editar", "Cancelar"]
    seeded.post(f"{manage}/cancelar")
    assert titles() == ["Painel", "Check-in", "Cancelamento"]


@pytest.mark.parametrize(("email", "status"), [(B, 404), (PARTICIPANT, 403), (None, 303)])
def test_only_the_owner_sees_the_dashboard(
    seeded: TestClient, email: str | None, status: int
) -> None:
    _login(seeded, A)
    manage = _create(seeded, capacity="73")
    seeded.cookies.clear()
    if email:
        _login(seeded, email)

    response = seeded.get(manage)

    assert response.status_code == status
    for value in ("Painel", "73", *LABELS):
        assert value not in response.text
