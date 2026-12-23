import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from infra.http.session_cookie import SESSION_COOKIE

ANA = {"name": "Ana <Silva>", "email": "ana@x.com", "password": "segredo123"}


def _register(client: TestClient, **changes: str) -> Response:
    return client.post("/cadastro", data={**ANA, **changes})


def test_registration_starts_a_session_that_survives_logout_and_login(client: TestClient) -> None:
    registered = _register(client)
    assert (registered.status_code, registered.headers["location"]) == (303, "/")
    home = client.get("/").text
    assert "Ana &lt;Silva&gt;" in home
    assert "Sair" in home

    token = client.cookies[SESSION_COOKIE]
    assert client.post("/sair").status_code == 303
    client.cookies.set(SESSION_COOKIE, token)
    assert "Ana" not in client.get("/").text, "o token antigo nao pode valer apos sair"

    client.cookies.clear()
    logged = client.post("/entrar", data={"email": "ANA@x.com", "password": "segredo123"})
    assert (logged.status_code, logged.headers["location"]) == (303, "/")
    assert "Ana" in client.get("/").text


def test_session_cookie_is_not_readable_by_scripts_nor_sent_by_other_sites(
    client: TestClient,
) -> None:
    cookie = _register(client).headers["set-cookie"]

    assert {"HttpOnly", "SameSite=Lax", "Path=/"} <= set(cookie.split("; "))


def test_repeated_email_is_409_and_keeps_what_was_typed(client: TestClient) -> None:
    _register(client)
    client.cookies.clear()

    response = _register(client, name="Outra", email="ANA@X.COM")

    assert response.status_code == 409
    assert "E-mail já cadastrado" in response.text
    assert 'value="Outra"' in response.text
    assert "segredo123" not in response.text
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"name": " "}, "Informe um nome"),
        ({"email": "ana"}, "Informe um e-mail válido"),
        ({"password": "1234567"}, "A senha precisa ter no mínimo 8 caracteres"),
    ],
)
def test_invalid_field_shows_its_message_and_creates_no_account(
    client: TestClient, changes: dict[str, str], message: str
) -> None:
    response = _register(client, **changes)

    assert response.status_code == 422
    assert message in response.text
    assert client.post("/entrar", data=ANA).status_code == 401


def test_empty_registration_is_422(client: TestClient) -> None:
    assert client.post("/cadastro").status_code == 422


@pytest.mark.parametrize("wrong", [{"password": "errada123"}, {"email": "outra@x.com"}])
def test_wrong_credentials_start_no_session(client: TestClient, wrong: dict[str, str]) -> None:
    _register(client)
    client.cookies.clear()

    response = client.post("/entrar", data={**ANA, **wrong})

    assert response.status_code == 401
    assert "E-mail ou senha inválidos" in response.text
    assert "set-cookie" not in response.headers
