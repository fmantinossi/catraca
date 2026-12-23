"""Cancelamento por HTTP: estados, posse e o efeito nas outras paginas."""

import asyncio
from collections import Counter
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from httpx2 import ASGITransport, AsyncClient, Response
from sqlalchemy import Engine, text

from config.env import Config
from domain.event.event_entity import Event
from infra.http.session_cookie import SESSION_COOKIE
from infra.queries.event.event_sqlalchemy_queries import EventSqlAlchemyQueries
from main import build_app
from seed import run_seed

OWNER = "dono@x.com"
PASSWORD = "segredo123"
FORM = {
    "name": "Outro nome",
    "starts_at": "2090-05-10T21:30",
    "venue": "Casa",
    "capacity": "9",
    "price": "50",
}


def _login(client: TestClient, email: str, password: str = PASSWORD) -> None:
    client.cookies.clear()
    response = client.post("/entrar", data={"email": email, "password": password})
    assert response.status_code == 303


def _register(client: TestClient) -> None:
    client.cookies.clear()
    client.post("/cadastro", data={"name": "Ana", "email": "ana@x.com", "password": PASSWORD})


def _manage(event: Event) -> str:
    return f"/organizador/eventos/{event.id.value}"


def _buy(client: TestClient, event: Event) -> Response:
    path = f"/eventos/{event.id.value}/comprar"
    return client.post(path, data={"card_number": "4000000000000003"})


def _execute(database: Engine, statement: str) -> None:
    with database.begin() as connection:
        connection.execute(text(statement))


def _event_row(database: Engine) -> tuple[object, ...]:
    with database.connect() as connection:
        return tuple(connection.execute(text("SELECT * FROM events")).one())


def test_owner_cancels_and_the_page_has_no_forms_left(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(3)
    manage = _manage(event)
    _login(client, OWNER)
    assert f'action="{manage}/cancelar"' in client.get(manage).text

    response = client.post(f"{manage}/cancelar")

    assert (response.status_code, response.headers["location"]) == (303, manage)
    page = client.get(manage).text
    assert "<dd>Cancelado</dd>" in page
    assert "Cancelamento</h2>" in page
    # Uma vez so, no lugar do campo de check-in.
    assert page.count("Evento cancelado") == 1
    assert manage + "/" not in page

    before = _event_row(database)
    for action, data in [
        ("cancelar", {}),
        ("editar", FORM),
        ("editar", {"capacity": "0"}),
        ("publicar", {}),
    ]:
        refused = client.post(f"{manage}/{action}", data=data)
        assert refused.status_code == 409
        assert '<p role="alert">Evento cancelado</p>' in refused.text
    assert _event_row(database) == before


def test_draft_is_409_and_can_still_be_published(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    manage = _manage(publish_event(3))
    _execute(database, "UPDATE events SET status = 'draft'")
    _login(client, OWNER)
    assert "/cancelar" not in client.get(manage).text

    response = client.post(f"{manage}/cancelar")

    assert response.status_code == 409
    assert "Só um evento publicado pode ser cancelado" in response.text
    assert "<dd>Rascunho</dd>" in response.text
    assert client.post(f"{manage}/publicar").status_code == 303


def test_started_event_can_be_cancelled(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    manage = _manage(publish_event(3))
    _execute(database, "UPDATE events SET starts_at = now() - interval '1 hour'")
    _login(client, OWNER)

    assert client.post(f"{manage}/cancelar").status_code == 303
    assert "<dd>Cancelado</dd>" in client.get(manage).text


@pytest.mark.parametrize(
    ("email", "status"),
    [("organizador.b@catraca.test", 404), ("participante@catraca.test", 403), (None, 303)],
)
def test_only_the_owner_cancels(
    config: Config,
    client: TestClient,
    database: Engine,
    publish_event: Callable[[int], Event],
    email: str | None,
    status: int,
) -> None:
    event = publish_event(3)
    run_seed(config)
    if email:
        _login(client, email, "catraca123")
    before = _event_row(database)

    response = client.post(f"{_manage(event)}/cancelar")

    assert response.status_code == status
    assert response.headers.get("location") == (None if email else "/entrar")
    assert event.name not in response.text
    assert _event_row(database) == before


def test_cancellation_reaches_the_storefront_and_the_buyer(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(3)
    _register(client)
    _buy(client, event)
    _execute(database, "UPDATE tickets SET status = 'confirmed', checked_in_at = now()")
    _buy(client, event)

    _login(client, OWNER)
    client.post(f"{_manage(event)}/cancelar")

    _login(client, "ana@x.com")
    mine = client.get("/meus-ingressos").text
    for label in ("estornado", "cancelado"):
        assert mine.count(f"<dt>Status</dt><dd>{label}</dd>") == 1
    assert _buy(client, event).status_code == 404
    assert client.get(f"/eventos/{event.id.value}").status_code == 404
    assert "Nenhum evento à venda" in client.get("/").text
    view = EventSqlAlchemyQueries(database).detail_for_organizer(
        event.id, event.organizer_id
    )
    assert view is not None
    assert view.available_seats == 0


def test_requests_at_once_have_no_server_error(
    config: Config, client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    events = [publish_event(50) for _ in range(3)]
    _login(client, OWNER)
    owner = {SESSION_COOKIE: client.cookies[SESSION_COOKIE]}
    _register(client)
    buyer = {SESSION_COOKIE: client.cookies[SESSION_COOKIE]}

    async def burst(event: Event) -> tuple[Counter[int], Counter[int]]:
        transport = ASGITransport(build_app(config))
        async with (
            AsyncClient(transport=transport, base_url="http://a", cookies=buyer) as buying,
            AsyncClient(transport=transport, base_url="http://a", cookies=owner) as managing,
        ):
            buy, cancel = f"/eventos/{event.id.value}/comprar", f"{_manage(event)}/cancelar"
            card = {"card_number": "4000000000000003"}
            first = [buying.post(buy, data=card) for _ in range(15)]
            cancels = [managing.post(cancel) for _ in range(2)]
            rest = [buying.post(buy, data=card) for _ in range(15)]
            done = [r.status_code for r in await asyncio.gather(*first, *cancels, *rest)]
        return Counter(done[:15] + done[17:]), Counter(done[15:17])

    for event in events:
        purchases, cancellations = asyncio.run(burst(event))
        assert set(purchases) <= {303, 404}
        assert cancellations == {303: 1, 409: 1}
    with database.connect() as connection:
        statuses = connection.execute(text("SELECT DISTINCT status FROM tickets")).scalars().all()
    assert set(statuses) <= {"cancelled"}
