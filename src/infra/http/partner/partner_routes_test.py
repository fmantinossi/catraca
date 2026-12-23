"""API de parceiros por HTTP: chave, campos, codigos e ordem dos erros."""

import asyncio
import json
import logging
from collections import Counter
from collections.abc import AsyncIterator, Callable
from dataclasses import replace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import ASGITransport, AsyncClient, Response
from sqlalchemy import Engine, text

from config.env import Config
from domain.event.event_entity import Event
from main import build_app

EVENTS = "/api/partner/events"
TICKETS = "/api/partner/tickets"
CARD = "4000000000000001"
VALID = {"buyerEmail": "ana@example.com", "cardNumber": CARD}


@pytest.fixture
def partner(config: Config, client: TestClient) -> TestClient:
    client.headers["X-Api-Key"] = config.partner_api_key
    return client


def _is_error(response: Response, status: int, code: str) -> bool:
    is_json = response.headers["content-type"] == "application/json"
    return is_json and (response.status_code, response.json()) == (status, {"error": code})


def _execute(database: Engine, statement: str) -> None:
    with database.begin() as connection:
        connection.execute(text(statement))


# Chave


@pytest.mark.parametrize("key", [None, "", "errada", "chave-dos-testes2", "ção".encode()])
@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", EVENTS),
        ("POST", f"{EVENTS}/abc/purchases"),
        ("GET", "/api/partner/tickets/abc"),
        ("GET", "/api/partner"),
        ("GET", "/api/partner/nao-existe"),
        ("DELETE", EVENTS),
    ],
)
def test_any_path_of_the_api_requires_the_key(
    client: TestClient, method: str, path: str, key: str | bytes | None
) -> None:
    headers = {} if key is None else {b"X-Api-Key": key if isinstance(key, bytes) else key.encode()}

    response = client.request(method, path, headers=headers, content=b"{")

    assert _is_error(response, 401, "unauthorized")


def test_key_is_checked_before_the_body_is_read(config: Config) -> None:
    reads = []

    async def body() -> AsyncIterator[bytes]:
        reads.append("corpo")
        yield b"{}"

    async def request() -> Response:
        transport = ASGITransport(build_app(config))
        async with AsyncClient(transport=transport, base_url="http://catraca") as http:
            return await http.post(f"{EVENTS}/abc/purchases", content=body())

    assert _is_error(asyncio.run(request()), 401, "unauthorized")
    assert reads == []


def test_host_header_does_not_bypass_the_key(client: TestClient) -> None:
    response = client.get(EVENTS, headers={"Host": "catraca/x?"})

    assert _is_error(response, 401, "unauthorized")


def test_unknown_route_and_method_are_json(partner: TestClient) -> None:
    for response in (
        partner.get("/api/partner"),
        partner.get("/api/partner/nao-existe"),
        partner.get(f"{EVENTS}/"),
        partner.delete(EVENTS),
    ):
        assert _is_error(response, 404, "not_found")
    assert partner.get("/api/partners").headers["content-type"].startswith("text/html")


def test_unexpected_error_is_json(config: Config) -> None:
    unreachable = replace(config, database_url="postgresql+psycopg://x:x@127.0.0.1:1/x")

    response = TestClient(build_app(unreachable)).get(
        EVENTS, headers={"X-Api-Key": config.partner_api_key}
    )

    assert _is_error(response, 500, "internal_error")


# Listagem


def test_listing_has_exactly_the_fields_of_the_contract(
    partner: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(2)
    # Publicacao so aceita minutos; o formato nao pode depender disso.
    _execute(database, "UPDATE events SET starts_at = starts_at + interval '1.5 seconds'")

    response = partner.get(EVENTS)

    assert (response.status_code, response.headers["content-type"]) == (200, "application/json")
    assert response.json() == [
        {
            "id": event.id.value,
            "name": "Show",
            "startsAt": "2090-02-01T20:00:01-03:00",
            "priceCents": 10_000,
            "availableSeats": 2,
        }
    ]


@pytest.mark.parametrize(
    "change", ["status = 'draft'", "status = 'cancelled'", "starts_at = now()"]
)
def test_listing_omits_events_off_sale(
    partner: TestClient, database: Engine, publish_event: Callable[[int], Event], change: str
) -> None:
    publish_event(2)
    _execute(database, f"UPDATE events SET {change}")

    assert partner.get(EVENTS).json() == []


def test_listing_brings_every_event_on_sale(
    partner: TestClient, publish_event: Callable[[int], Event]
) -> None:
    published = {publish_event(1).id.value for _ in range(120)}

    listed = [item["id"] for item in partner.get(EVENTS).json()]

    assert len(listed) == 120
    assert set(listed) == published


# Compra


def _purchase(partner: TestClient, event_id: str, body: object = VALID) -> Response:
    return partner.post(f"{EVENTS}/{event_id}/purchases", json=body)


def _count_tickets(database: Engine) -> int:
    with database.connect() as connection:
        return len(connection.execute(text("SELECT id FROM tickets")).all())


def test_purchase_is_accepted_as_pending_without_an_account(
    partner: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(2)

    response = _purchase(partner, event.id.value, {**VALID, "extra": 1})

    assert (response.status_code, response.headers["content-type"]) == (202, "application/json")
    with database.connect() as connection:
        [ticket] = connection.execute(text("SELECT * FROM tickets")).mappings()
    assert response.json() == {
        "ticketId": ticket["id"],
        "code": ticket["code"],
        "status": "pending",
    }
    assert (ticket["buyer_email"], ticket["buyer_user_id"]) == ("ana@example.com", None)
    assert (ticket["event_id"], ticket["price_paid_cents"]) == (event.id.value, 10_000)
    assert partner.get(EVENTS).json()[0]["availableSeats"] == 1


@pytest.mark.parametrize(
    "content_type",
    [
        None,
        "application/json; charset=utf-8",
        "application/json; charset=nao-existe",
        "application/x-www-form-urlencoded",
        "text/plain",
        ";;",
    ],
)
def test_valid_json_is_accepted_with_any_content_type(
    partner: TestClient, publish_event: Callable[[int], Event], content_type: str | None
) -> None:
    path = f"{EVENTS}/{publish_event(1).id.value}/purchases"
    headers = {} if content_type is None else {"Content-Type": content_type}

    response = partner.post(path, content=json.dumps(VALID).encode(), headers=headers)

    assert response.status_code == 202


INVALID_EMAILS: list[object] = ["", "ana", "ana@x", "a\x00@x.com", "\ud800@x.com", None, 1, [], {}]
INVALID_CARDS: list[object] = [
    "",
    "123",
    f"{CARD}1",
    f"{CARD}\n",
    "4000 0000 0000 0001",
    "٤" * 16,
    int(CARD),
    None,
    True,
    [CARD],
]
INVALID_BODIES = [
    b"",
    b"{",
    b"[]",
    b"null",
    b"1",
    b'"texto"',
    b"{}",
    b"\xff\xfe\x00",
    b'{"buyerEmail":"ana@example.com"}',
    b'{"cardNumber":"4000000000000001"}',
    b'{"buyerEmail":"ana@example.com","cardNumber":"4000000000000001","x":"\xff"}',
    b'{"buyerEmail":"ana@example.com","cardNumber":"4000000000000001","x":NaN}',
    # Fundo demais e numero longo demais para o modulo json.
    b"[" * 200_000,
    b'{"x":' * 200_000,
    b'{"x":' + b"1" * 10_000 + b"}",
    *(json.dumps({**VALID, "buyerEmail": email}).encode() for email in INVALID_EMAILS),
    *(json.dumps({**VALID, "cardNumber": card}).encode() for card in INVALID_CARDS),
]


def test_invalid_body_is_422_before_anything_about_the_event(
    partner: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    on_sale, sold_out, draft = (publish_event(1).id.value for _ in range(3))
    _execute(database, f"UPDATE events SET status = 'draft' WHERE id = '{draft}'")
    assert _purchase(partner, sold_out).status_code == 202

    for body in INVALID_BODIES:
        for event_id in (on_sale, sold_out, draft, str(uuid4()), "abc"):
            response = partner.post(f"{EVENTS}/{event_id}/purchases", content=body)
            assert _is_error(response, 422, "invalid_request"), (body[:80], event_id)
    assert _count_tickets(database) == 1


@pytest.mark.parametrize("event_id", [str(uuid4()), "abc", "%00", "%F0%9F%8E%AB", "x" * 5_000])
def test_missing_or_malformed_event_is_not_available(partner: TestClient, event_id: str) -> None:
    assert _is_error(_purchase(partner, event_id), 404, "event_not_available")


@pytest.mark.parametrize(
    "change", ["status = 'draft'", "status = 'cancelled'", "starts_at = now()"]
)
def test_event_off_sale_is_not_available_even_without_seats(
    partner: TestClient, database: Engine, publish_event: Callable[[int], Event], change: str
) -> None:
    event_id = publish_event(1).id.value
    _purchase(partner, event_id)
    _execute(database, f"UPDATE events SET {change}")

    assert _is_error(_purchase(partner, event_id), 404, "event_not_available")
    assert _count_tickets(database) == 1


def test_event_without_seats_is_sold_out(
    partner: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event_id = publish_event(1).id.value
    _purchase(partner, event_id)

    assert _is_error(_purchase(partner, event_id), 409, "sold_out")
    assert _count_tickets(database) == 1


# Consulta


@pytest.mark.parametrize("status", ["pending", "confirmed", "declined", "cancelled", "refunded"])
def test_ticket_has_exactly_the_fields_of_the_contract(
    partner: TestClient, database: Engine, publish_event: Callable[[int], Event], status: str
) -> None:
    event = publish_event(1)
    bought = _purchase(partner, event.id.value).json()
    _execute(database, f"UPDATE tickets SET status = '{status}'")

    response = partner.get(f"{TICKETS}/{bought['ticketId']}")

    expected = {**bought, "eventId": event.id.value, "status": status, "checkedIn": False}
    assert (response.status_code, response.json()) == (200, expected)


def test_checked_in_ticket_sold_by_the_storefront_is_found(
    partner: TestClient, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(1)
    data = {"name": "Ana", "email": "ana@x.com", "password": "segredo123"}
    partner.post("/cadastro", data=data)
    partner.post(f"/eventos/{event.id.value}/comprar", data={"card_number": CARD})
    _execute(database, "UPDATE tickets SET status = 'confirmed', checked_in_at = now()")
    with database.connect() as connection:
        [ticket] = connection.execute(text("SELECT id, code FROM tickets")).mappings()

    response = partner.get(f"{TICKETS}/{ticket['id']}")

    assert response.json() == {
        "ticketId": ticket["id"],
        "code": ticket["code"],
        "eventId": event.id.value,
        "status": "confirmed",
        "checkedIn": True,
    }


@pytest.mark.parametrize("ticket_id", [str(uuid4()), "abc", "%00", "%F0%9F%8E%AB"])
def test_missing_or_malformed_ticket_is_not_found(partner: TestClient, ticket_id: str) -> None:
    assert _is_error(partner.get(f"{TICKETS}/{ticket_id}"), 404, "ticket_not_found")


def test_card_number_is_not_logged(
    partner: TestClient,
    publish_event: Callable[[int], Event],
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.DEBUG):
        _purchase(partner, publish_event(1).id.value)
        _purchase(partner, "abc", {"cardNumber": CARD})

    assert CARD not in caplog.text


# Rajada


def test_thirty_purchases_at_once_sell_exactly_the_capacity(
    config: Config, database: Engine, publish_event: Callable[[int], Event]
) -> None:
    async def burst(event: Event) -> Counter[tuple[int, str]]:
        async with AsyncClient(
            transport=ASGITransport(build_app(config)),
            base_url="http://catraca",
            headers={"X-Api-Key": config.partner_api_key},
        ) as http:
            path = f"{EVENTS}/{event.id.value}/purchases"
            responses = await asyncio.gather(*(http.post(path, json=VALID) for _ in range(30)))
        return Counter((r.status_code, r.json().get("error", "")) for r in responses)

    for _ in range(3):
        assert asyncio.run(burst(publish_event(5))) == {(202, ""): 5, (409, "sold_out"): 25}
    assert _count_tickets(database) == 15
