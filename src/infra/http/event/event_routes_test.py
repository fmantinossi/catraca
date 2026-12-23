from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from config.env import Config
from infra.http.formats import date_time_input
from seed import run_seed

AREA = "/organizador"
EVENTS = "/organizador/eventos"
A, B, PARTICIPANT = (
    "organizador.a@catraca.test",
    "organizador.b@catraca.test",
    "participante@catraca.test",
)
EVENT = {
    "name": "Show do Trio",
    "starts_at": "2090-05-10T21:30",
    "venue": "Bar do Zé",
    "capacity": "73",
    "price": "1.234,56",
}
YESTERDAY = date_time_input(datetime.now(UTC) - timedelta(days=1))
INVALID = [
    ({"name": " "}, "Informe um nome"),
    ({"venue": ""}, "Informe um local"),
    ({"capacity": "0"}, "A lotação precisa ser um número inteiro"),
    ({"capacity": "1,5"}, "A lotação precisa ser um número inteiro"),
    ({"price": "0"}, "Informe um preço maior que zero"),
    ({"price": "-10"}, "Informe um preço maior que zero"),
    ({"starts_at": YESTERDAY}, "A data de início precisa estar no futuro"),
    ({"starts_at": ""}, "Informe a data e a hora de início"),
]


@pytest.fixture
def seeded(config: Config, client: TestClient) -> TestClient:
    run_seed(config)
    return client


def _login(client: TestClient, email: str) -> str:
    client.cookies.clear()
    response = client.post("/entrar", data={"email": email, "password": "catraca123"})
    return response.headers["location"]


def _create(client: TestClient, **changes: str) -> str:
    """Cria o evento de quem esta na sessao e devolve o endereco da gestao."""
    response = client.post(EVENTS, data={**EVENT, **changes})
    assert response.status_code == 303
    return response.headers["location"]


def _public(manage: str) -> str:
    return manage.replace(EVENTS, "/eventos")


def _row(database: Engine) -> tuple[object, ...]:
    with database.connect() as connection:
        return tuple(connection.execute(text("SELECT * FROM events")).one())


# Acesso


def test_visitor_is_sent_to_the_login(client: TestClient) -> None:
    for method, path in [("GET", AREA), ("GET", f"{EVENTS}/novo"), ("POST", EVENTS)]:
        response = client.request(method, path)
        assert (response.status_code, response.headers["location"]) == (303, "/entrar")


def test_participant_gets_403_and_creates_nothing(seeded: TestClient, database: Engine) -> None:
    assert _login(seeded, PARTICIPANT) == "/"

    response = seeded.get(AREA)

    assert response.status_code == 403
    assert "Área do organizador" not in response.text
    assert seeded.post(EVENTS, data=EVENT).status_code == 403
    with database.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM events")).scalar_one() == 0


def test_role_sent_in_the_registration_is_ignored(client: TestClient) -> None:
    client.post(
        "/cadastro",
        data={"name": "Eva", "email": "eva@x.com", "password": "segredo123", "role": "organizer"},
    )

    assert client.get(AREA).status_code == 403


def test_each_organizer_lists_only_their_own_events(seeded: TestClient) -> None:
    assert _login(seeded, A) == AREA
    _create(seeded, name="Evento de A")
    _login(seeded, B)
    _create(seeded, name="Evento de B")

    listed_to_b = seeded.get(AREA).text
    _login(seeded, A)
    listed_to_a = seeded.get(AREA).text

    assert "Evento de B" in listed_to_b
    assert "Evento de A" not in listed_to_b
    assert "Evento de A" in listed_to_a
    assert "Evento de B" not in listed_to_a


def test_foreign_event_looks_like_a_missing_one(seeded: TestClient, database: Engine) -> None:
    _login(seeded, A)
    foreign = _create(seeded)
    before = _row(database)
    missing = f"{EVENTS}/8a4c0c62-6b0e-4a53-9d43-0c3a3e1f2a11"
    _login(seeded, B)

    for method, action, data in [
        ("GET", "", {}),
        ("POST", "/editar", {**EVENT, "name": "Tomado"}),
        ("POST", "/editar", {"capacity": "0"}),
        ("POST", "/publicar", {}),
    ]:
        denied = seeded.request(method, foreign + action, data=data)
        absent = seeded.request(method, missing + action, data=data)
        assert denied.status_code == absent.status_code == 404
        assert denied.text == absent.text
    assert _row(database) == before


@pytest.mark.parametrize(("email", "status"), [(B, 404), (PARTICIPANT, 403), (None, 303)])
def test_refused_access_shows_nothing_about_the_event(
    seeded: TestClient, email: str | None, status: int
) -> None:
    _login(seeded, A)
    manage = _create(seeded)
    seeded.cookies.clear()
    if email:
        _login(seeded, email)

    for response in (
        seeded.get(manage),
        seeded.post(f"{manage}/editar", data={}),
        seeded.post(f"{manage}/publicar"),
    ):
        assert response.status_code == status
        for value in ("Show do Trio", "Bar do Zé", "73", "1.234,56", "10/05/2090"):
            assert value not in response.text


# Criar


def test_new_event_is_a_draft_on_its_own_page(seeded: TestClient) -> None:
    _login(seeded, A)
    page = seeded.get(_create(seeded))

    assert page.status_code == 200
    for value in ("Show do Trio", "Bar do Zé", "73", "R$ 1.234,56", "10/05/2090 às 21:30"):
        assert value in page.text
    assert "Rascunho" in page.text


@pytest.mark.parametrize(("changes", "message"), INVALID)
def test_invalid_event_is_refused_and_keeps_what_was_typed(
    seeded: TestClient, changes: dict[str, str], message: str
) -> None:
    _login(seeded, A)
    typed = {**EVENT, **changes}

    response = seeded.post(EVENTS, data=typed)

    assert response.status_code == 422
    assert message in response.text
    for name, value in typed.items():
        if value.strip():
            assert f'name="{name}"' in response.text
            assert f'value="{value}"' in response.text
    assert "Você ainda não tem eventos" in seeded.get(AREA).text


def test_empty_form_is_422(seeded: TestClient) -> None:
    _login(seeded, A)

    assert seeded.post(EVENTS).status_code == 422


def test_name_and_venue_are_escaped_everywhere(seeded: TestClient) -> None:
    _login(seeded, A)
    script = '<script>alert("x")</script>'
    manage = _create(seeded, name=script, venue=f"{script}'")
    seeded.post(f"{manage}/publicar")

    refused = seeded.post(EVENTS, data={**EVENT, "name": script, "capacity": "0"})
    pages = [seeded.get(path) for path in (manage, AREA, "/", _public(manage))]

    for page in [refused, *pages]:
        assert "<script>alert" not in page.text
        assert "&lt;script&gt;" in page.text


# Editar


def test_edit_changes_every_value(seeded: TestClient) -> None:
    _login(seeded, A)
    manage = _create(seeded)

    response = seeded.post(
        f"{manage}/editar",
        data={"name": "Workshop", "starts_at": "2091-01-02T08:05", "venue": "Sala 2",
              "capacity": "9", "price": "50"},
    )  # fmt: skip

    assert (response.status_code, response.headers["location"]) == (303, manage)
    page = seeded.get(manage).text
    for value in ("Workshop", "02/01/2091 às 08:05", "Sala 2", "<dd>9</dd>", "R$ 50,00"):
        assert value in page


def test_saving_the_form_untouched_changes_nothing(seeded: TestClient, database: Engine) -> None:
    _login(seeded, A)
    manage = _create(seeded)
    before = _row(database)
    page = seeded.get(manage).text
    shown = {**EVENT, "price": "1234,56"}
    for name, value in shown.items():
        assert f'name="{name}"' in page
        assert f'value="{value}"' in page

    assert seeded.post(f"{manage}/editar", data=shown).status_code == 303
    assert _row(database) == before


@pytest.mark.parametrize(("changes", "message"), INVALID)
def test_invalid_edit_is_refused_and_changes_nothing(
    seeded: TestClient, database: Engine, changes: dict[str, str], message: str
) -> None:
    _login(seeded, A)
    manage = _create(seeded)
    before = _row(database)

    response = seeded.post(f"{manage}/editar", data={**EVENT, "name": "Digitado", **changes})

    assert response.status_code == 422
    assert message in response.text
    if "name" not in changes:
        assert 'value="Digitado"' in response.text
    assert "<h1>Show do Trio</h1>" in response.text
    assert _row(database) == before


# Publicar


def test_only_the_published_event_is_public(seeded: TestClient) -> None:
    _login(seeded, A)
    manage = _create(seeded)
    seeded.cookies.clear()
    assert "Show do Trio" not in seeded.get("/").text
    assert seeded.get(_public(manage)).status_code == 404

    _login(seeded, A)
    assert seeded.post(f"{manage}/publicar").headers["location"] == manage
    managed = seeded.get(manage).text
    assert "Publicado" in managed
    assert "/publicar" not in managed

    seeded.cookies.clear()
    for page in (seeded.get("/"), seeded.get(_public(manage))):
        assert page.status_code == 200
        for value in ("Show do Trio", "10/05/2090 às 21:30", "Bar do Zé", "R$ 1.234,56"):
            assert value in page.text


def test_publishing_twice_is_409_on_the_management_page(seeded: TestClient) -> None:
    _login(seeded, A)
    manage = _create(seeded)
    seeded.post(f"{manage}/publicar")

    response = seeded.post(f"{manage}/publicar")

    assert response.status_code == 409
    assert "O evento já está publicado" in response.text


def test_draft_whose_start_has_passed_is_not_published(
    seeded: TestClient, database: Engine
) -> None:
    _login(seeded, A)
    manage = _create(seeded)
    with database.begin() as connection:
        connection.execute(text("UPDATE events SET starts_at = now() - interval '1 minute'"))

    response = seeded.post(f"{manage}/publicar")

    assert response.status_code == 422
    assert "A data de início precisa estar no futuro" in response.text
    assert "Rascunho" in response.text


def test_cancelled_event_has_no_forms_and_refuses_direct_requests(
    seeded: TestClient, database: Engine
) -> None:
    _login(seeded, A)
    manage = _create(seeded)
    with database.begin() as connection:
        connection.execute(text("UPDATE events SET status = 'cancelled'"))
    before = _row(database)

    page = seeded.get(manage)
    assert page.status_code == 200
    assert "Cancelado" in page.text
    assert manage + "/" not in page.text

    for action, data in [("editar", EVENT), ("editar", {}), ("publicar", {})]:
        response = seeded.post(f"{manage}/{action}", data=data)
        assert response.status_code == 409
        assert "Evento cancelado" in response.text
    assert _row(database) == before
    assert "Show do Trio" not in seeded.get("/").text
    assert seeded.get(_public(manage)).status_code == 404


# Vitrine


def test_storefront_is_paginated(seeded: TestClient, database: Engine) -> None:
    _login(seeded, A)
    _create(seeded)
    with database.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO events SELECT gen_random_uuid()::text, organizer_id,"
                " 'Evento ' || n, starts_at + n * interval '1 day', venue, capacity,"
                " price_cents, 'published', created_at FROM events, generate_series(1, 101) n"
            )
        )

    first, second = seeded.get("/").text, seeded.get("/?page=2").text

    assert "Evento 100<" in first
    assert "Evento 101<" not in first
    assert 'href="?page=2"' in first
    assert "Evento 101<" in second
    for invalid in ("0", "-1", "abc", "9" * 30):
        assert seeded.get("/", params={"page": invalid}).text == first


def test_unknown_page_is_404(client: TestClient) -> None:
    for path in ("/nao-existe", "/eventos/abc", "/eventos/8a4c0c62-6b0e-4a53-9d43-0c3a3e1f2a11"):
        missing = client.get(path)
        assert missing.status_code == 404
        assert "Página não encontrada" in missing.text
