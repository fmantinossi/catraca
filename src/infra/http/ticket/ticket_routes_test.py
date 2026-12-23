"""Compra e "Meus ingressos" por HTTP."""

import asyncio
import logging
from collections import Counter
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from httpx2 import ASGITransport, AsyncClient, Response
from sqlalchemy import Engine, text

from config.env import Config
from domain.event.event_entity import Event
from infra.http.session_cookie import SESSION_COOKIE
from main import build_app

CARD = "4111222233330001"
MINE = "/meus-ingressos"
OWNER = {"email": "dono@x.com", "password": "segredo123"}


def _register(client: TestClient, name: str) -> None:
    client.cookies.clear()
    data = {"name": name, "email": f"{name.lower()}@x.com", "password": "segredo123"}
    assert client.post("/cadastro", data=data).status_code == 303


def _buy(client: TestClient, event: Event, card: str = CARD) -> Response:
    return client.post(f"/eventos/{event.id.value}/comprar", data={"card_number": card})


def _page(client: TestClient, event: Event) -> str:
    return client.get(f"/eventos/{event.id.value}").text


def _tickets(database: Engine) -> list[dict[str, object]]:
    with database.connect() as connection:
        rows = connection.execute(text("SELECT * FROM tickets ORDER BY created_at"))
        return [dict(row) for row in rows.mappings()]


def test_purchase_leads_to_my_tickets_with_a_pending_ticket(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(3)
    _register(client, "Ana")
    assert "Você ainda não comprou ingressos" in client.get(MINE).text
    assert "<dt>Vagas disponíveis</dt><dd>3</dd>" in _page(client, event)

    response = _buy(client, event)

    assert (response.status_code, response.headers["location"]) == (303, MINE)
    [ticket] = _tickets(database)
    page = client.get(MINE).text
    for value in ("Show", "01/02/2090 às 20:00", "Bar", "pendente", ticket["code"], "R$ 100,00"):
        assert str(value) in page
    assert (ticket["status"], ticket["buyer_email"]) == ("pending", "ana@x.com")
    assert "<dt>Vagas disponíveis</dt><dd>2</dd>" in _page(client, event)
    assert "Vagas disponíveis: 2" in client.get("/").text


def test_each_participant_sees_only_their_own_tickets(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(3)
    _register(client, "Ana")
    _buy(client, event)
    [ticket] = _tickets(database)

    _register(client, "Bia")

    page = client.get(MINE).text
    assert str(ticket["code"]) not in page
    assert "Você ainda não comprou ingressos" in page


@pytest.mark.parametrize(
    ("status", "label"),
    [
        ("pending", "pendente"),
        ("confirmed", "confirmado"),
        ("declined", "recusado"),
        ("cancelled", "cancelado"),
        ("refunded", "estornado"),
    ],
)
def test_status_appears_with_the_label_of_the_interface(
    client: TestClient,
    database: Engine,
    publish_event: Callable[[int], Event],
    status: str,
    label: str,
) -> None:
    _register(client, "Ana")
    _buy(client, publish_event(3))
    with database.begin() as connection:
        connection.execute(text("UPDATE tickets SET status = :status"), {"status": status})

    assert f"<dt>Status</dt><dd>{label}</dd>" in client.get(MINE).text


@pytest.mark.parametrize("card", ["", "123", "4" * 17, "400000000000000a"])
def test_invalid_card_is_422_on_the_event_page_and_creates_nothing(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event], card: str
) -> None:
    event = publish_event(3)
    _register(client, "Ana")

    response = _buy(client, event, card)

    assert response.status_code == 422
    assert "O cartão precisa ter 16 dígitos" in response.text
    assert "<h1>Show</h1>" in response.text
    assert not card or card not in response.text
    assert _tickets(database) == []


def test_sold_out_event_has_no_form_and_refuses_direct_requests(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(1)
    _register(client, "Ana")
    _buy(client, event)

    page = _page(client, event)
    assert page.count("Ingressos esgotados") == 1
    assert "/comprar" not in page
    assert "Ingressos esgotados" in client.get("/").text

    response = _buy(client, event)
    assert response.status_code == 409
    assert response.text.count("Ingressos esgotados") == 1
    assert len(_tickets(database)) == 1


def test_invalid_card_is_reported_even_when_sold_out(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(1)
    _register(client, "Ana")
    _buy(client, event)

    response = _buy(client, event, "123")

    assert response.status_code == 422
    assert '<p role="alert">O cartão precisa ter 16 dígitos</p>' in response.text
    assert response.text.count("Ingressos esgotados") == 1
    assert "O cartão" not in _page(client, event)
    assert len(_tickets(database)) == 1


def test_only_participants_buy(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(3)

    for response in (_buy(client, event), client.get(MINE)):
        assert (response.status_code, response.headers["location"]) == (303, "/entrar")
    assert "/comprar" not in _page(client, event)

    client.post("/entrar", data=OWNER)
    assert _buy(client, event).status_code == client.get(MINE).status_code == 403
    assert "/comprar" not in _page(client, event)
    assert _tickets(database) == []


@pytest.mark.parametrize("status", ["draft", "cancelled"])
def test_event_off_sale_looks_like_a_missing_one(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event], status: str
) -> None:
    event = publish_event(3)
    _register(client, "Ana")
    with database.begin() as connection:
        connection.execute(text("UPDATE events SET status = :status"), {"status": status})

    off_sale = _buy(client, event)
    malformed = client.post("/eventos/abc/comprar", data={"card_number": CARD})

    assert off_sale.status_code == malformed.status_code == 404
    assert off_sale.text == malformed.text
    assert _tickets(database) == []


def test_started_event_is_off_sale_but_keeps_its_management_and_tickets(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(3)
    _register(client, "Ana")
    _buy(client, event)
    with database.begin() as connection:
        connection.execute(text("UPDATE tickets SET status = 'confirmed'"))
        connection.execute(text("UPDATE events SET starts_at = now()"))

    assert _buy(client, event).status_code == 404
    assert "Nenhum evento à venda" in client.get("/").text
    assert client.get(f"/eventos/{event.id.value}").status_code == 404
    [ticket] = _tickets(database)
    assert ticket["status"] == "confirmed"
    mine = client.get(MINE).text
    assert "confirmado" in mine
    assert str(ticket["code"]) in mine

    client.cookies.clear()
    client.post("/entrar", data=OWNER)
    managed = client.get(f"/organizador/eventos/{event.id.value}")
    assert managed.status_code == 200
    assert "<h1>Show</h1>" in managed.text


def test_editing_respects_the_tickets_already_sold(
    client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(3)
    edit = f"/organizador/eventos/{event.id.value}/editar"
    fields = {"name": "Show", "starts_at": "2090-02-01T20:00", "venue": "Bar", "price": "150"}
    _register(client, "Ana")
    _buy(client, event)
    _buy(client, event)

    client.cookies.clear()
    client.post("/entrar", data=OWNER)
    refused = client.post(edit, data={**fields, "capacity": "1"})
    assert refused.status_code == 409
    assert "A lotação não pode ficar menor que as vagas ocupadas" in refused.text
    assert "<dt>Lotação</dt><dd>3</dd>" in refused.text

    assert client.post(edit, data={**fields, "capacity": "2"}).status_code == 303
    assert "<dt>Vagas disponíveis</dt><dd>0</dd>" in _page(client, event)
    assert client.post(edit, data={**fields, "capacity": "4"}).status_code == 303
    assert "<dt>Vagas disponíveis</dt><dd>2</dd>" in _page(client, event)

    # O preco novo vale so para a compra feita depois dele.
    client.cookies.clear()
    client.post("/entrar", data={"email": "ana@x.com", "password": "segredo123"})
    _buy(client, event)
    assert [ticket["price_paid_cents"] for ticket in _tickets(database)] == [10_000, 10_000, 15_000]


def test_card_number_is_neither_stored_nor_logged(
    client: TestClient,
    database: Engine,
    publish_event: Callable[[int], Event],
    caplog: pytest.LogCaptureFixture,
) -> None:
    event = publish_event(3)
    _register(client, "Ana")
    with caplog.at_level(logging.DEBUG):
        _buy(client, event)

    with database.connect() as connection:
        stored = connection.execute(
            text("SELECT t::text || c::text FROM tickets t JOIN charges c ON c.ticket_id = t.id")
        ).scalar_one()
    assert CARD not in stored
    assert CARD not in caplog.text


def test_thirty_purchases_at_once_have_no_server_error(
    config: Config, client: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    events = [publish_event(5) for _ in range(3)]
    _register(client, "Ana")
    cookies = {SESSION_COOKIE: client.cookies[SESSION_COOKIE]}

    async def burst(event: Event) -> Counter[int]:
        transport = ASGITransport(build_app(config))
        async with AsyncClient(
            transport=transport, base_url="http://catraca", cookies=cookies
        ) as http:
            path = f"/eventos/{event.id.value}/comprar"
            responses = await asyncio.gather(
                *(http.post(path, data={"card_number": CARD}) for _ in range(30))
            )
        return Counter(response.status_code for response in responses)

    for event in events:
        assert asyncio.run(burst(event)) == {303: 5, 409: 25}
    assert len(_tickets(database)) == 15
