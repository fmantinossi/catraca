"""API de parceiros por HTTP: chave, campos, codigos e ordem dos erros."""

import asyncio
from collections.abc import AsyncIterator, Callable
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from httpx2 import ASGITransport, AsyncClient, Response
from sqlalchemy import Engine, text

from config.env import Config
from domain.event.event_entity import Event
from main import build_app

EVENTS = "/api/partner/events"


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
