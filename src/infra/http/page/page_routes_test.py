import pytest
from fastapi.testclient import TestClient

from config.env import Config
from seed import run_seed

AREA = "/organizador"


@pytest.fixture
def seeded(config: Config, client: TestClient) -> TestClient:
    run_seed(config)
    return client


def _login(client: TestClient, email: str) -> str:
    response = client.post("/entrar", data={"email": email, "password": "catraca123"})
    return response.headers["location"]


def test_visitor_is_sent_to_the_login(client: TestClient) -> None:
    response = client.get(AREA)

    assert (response.status_code, response.headers["location"]) == (303, "/entrar")


def test_participant_gets_403_without_the_area(seeded: TestClient) -> None:
    assert _login(seeded, "participante@catraca.test") == "/"

    response = seeded.get(AREA)

    assert response.status_code == 403
    assert "Área do organizador" not in response.text


def test_organizer_enters_the_area_after_login(seeded: TestClient) -> None:
    assert _login(seeded, "organizador.a@catraca.test") == AREA

    response = seeded.get(AREA)

    assert response.status_code == 200
    assert "Área do organizador" in response.text


def test_role_sent_in_the_registration_is_ignored(client: TestClient) -> None:
    client.post(
        "/cadastro",
        data={"name": "Eva", "email": "eva@x.com", "password": "segredo123", "role": "organizer"},
    )

    assert client.get(AREA).status_code == 403


def test_home_and_unknown_page_are_public(client: TestClient) -> None:
    assert client.get("/").status_code == 200
    missing = client.get("/nao-existe")
    assert missing.status_code == 404
    assert "Página não encontrada" in missing.text
