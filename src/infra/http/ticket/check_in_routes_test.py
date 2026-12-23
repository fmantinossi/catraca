"""Check-in por HTTP: mensagens de R10 na pagina de gestao, acesso e leituras simultaneas."""

import asyncio
import re
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from httpx2 import ASGITransport, AsyncClient, Response
from sqlalchemy import Engine, text

from config.env import Config
from domain.event.event_entity import Event
from domain.ticket.ticket_entity import Ticket
from domain.user.email_vo import Email
from domain.user.role_vo import Role
from domain.user.user_entity import User
from infra.http.session_cookie import SESSION_COOKIE
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from infra.repository.user.user_sqlalchemy_repository import UserSqlAlchemyRepository
from main import build_app

INVALID = "Ingresso inválido para este evento"
CANCELLED = "Evento cancelado"
NOT_CONFIRMED = "Ingresso não confirmado"
USED = "Ingresso já utilizado"
ADMITTED = "Entrada liberada"
MESSAGES = (INVALID, CANCELLED, NOT_CONFIRMED, USED, ADMITTED)


@pytest.fixture
def sell(database: Engine) -> Callable[..., Ticket]:
    """`sell(event)` grava um ingresso confirmado; `sell(event, confirmed=False)`, recusado."""

    def sell(event: Event, *, confirmed: bool = True) -> Ticket:
        ticket = Ticket.create(
            event_id=event.id,
            buyer_user_id=None,
            buyer_email=Email.create("ana@x.com"),
            price=event.price,
            now=datetime.now(UTC),
        )
        if confirmed:
            ticket.confirm()
        else:
            ticket.decline()
        TicketSqlAlchemyRepository(database).save(ticket)
        return ticket

    return sell


def _manage(event: Event) -> str:
    return f"/organizador/eventos/{event.id.value}"


def _login(client: TestClient, email: str = "dono@x.com") -> None:
    client.cookies.clear()
    response = client.post("/entrar", data={"email": email, "password": "segredo123"})
    assert response.status_code == 303


def _check_in(client: TestClient, event: Event, code: str) -> Response:
    return client.post(f"{_manage(event)}/check-in", data={"code": code})


def _answer(response: Response) -> tuple[int, str]:
    """Status e a mensagem, que precisa ser a unica de R10 na secao.

    Fora da secao, a gestao pode repetir "Evento cancelado" como estado do evento (F06).
    """
    section = re.search(
        r'<section aria-labelledby="check-in-title">.*?</section>', response.text, re.DOTALL
    )
    assert section is not None
    [shown] = [message for message in MESSAGES if message in section[0]]
    assert section[0].count(shown) == 1
    assert "<h1>Show</h1>" in response.text
    return response.status_code, shown


def _checked_in(database: Engine) -> int:
    with database.connect() as connection:
        rows = connection.execute(text("SELECT id FROM tickets WHERE checked_in_at IS NOT NULL"))
        return len(rows.all())


def _set_event(database: Engine, event: Event, assignment: str) -> None:
    with database.begin() as connection:
        connection.execute(
            text(f"UPDATE events SET {assignment} WHERE id = :id"), {"id": event.id.value}
        )


def test_each_situation_has_its_message_in_the_section(
    client: TestClient,
    database: Engine,
    publish_event: Callable[[int], Event],
    sell: Callable[..., Ticket],
) -> None:
    event, other = publish_event(5), publish_event(5)
    # E quando o check-in acontece de verdade.
    _set_event(database, event, "starts_at = now() - interval '1 hour'")
    ticket, declined, foreign = sell(event), sell(event, confirmed=False), sell(other)
    _login(client)
    page = client.get(_manage(event)).text
    assert 'name="code"' in page
    assert not [message for message in MESSAGES if message in page]

    for code in (foreign.code.value, "ZZZZZZZZ", "", "  ", "<b>"):
        assert _answer(_check_in(client, event, code)) == (422, INVALID)
    assert _answer(_check_in(client, event, declined.code.value)) == (409, NOT_CONFIRMED)
    assert _checked_in(database) == 0

    admitted = _check_in(client, event, f" {ticket.code.value.lower()} ")
    assert _answer(admitted) == (200, ADMITTED)
    assert ticket.code.value.lower() not in admitted.text
    assert _answer(_check_in(client, event, ticket.code.value)) == (409, USED)
    assert _checked_in(database) == 1
    assert ADMITTED not in client.get(_manage(event)).text


def test_missing_field_is_an_invalid_code(
    client: TestClient, publish_event: Callable[[int], Event]
) -> None:
    event = publish_event(1)
    _login(client)

    assert _answer(client.post(f"{_manage(event)}/check-in")) == (422, INVALID)


def test_cancelled_event_shows_the_message_instead_of_the_field(
    client: TestClient,
    database: Engine,
    publish_event: Callable[[int], Event],
    sell: Callable[..., Ticket],
) -> None:
    event, other = publish_event(5), publish_event(5)
    confirmed, declined, foreign = sell(event), sell(event, confirmed=False), sell(other)
    _set_event(database, event, "status = 'cancelled'")
    _login(client)

    page = client.get(_manage(event))
    assert _answer(page) == (200, CANCELLED)
    assert "<form" not in page.text.split("<main>")[1]

    for ticket in (confirmed, declined):
        assert _answer(_check_in(client, event, ticket.code.value)) == (409, CANCELLED)
    assert _answer(_check_in(client, event, foreign.code.value)) == (422, INVALID)
    assert _checked_in(database) == 0


def test_only_the_owner_checks_in(
    client: TestClient,
    database: Engine,
    publish_event: Callable[[int], Event],
    sell: Callable[..., Ticket],
) -> None:
    event = publish_event(5)
    ticket = sell(event)
    now = datetime.now(UTC)
    for email, role in (("outro@x.com", Role.ORGANIZER), ("bia@x.com", Role.PARTICIPANT)):
        UserSqlAlchemyRepository(database).save(
            User.create(name="Outra", email=email, password="segredo123", now=now, role=role)
        )

    visitor = _check_in(client, event, ticket.code.value)
    assert (visitor.status_code, visitor.headers["location"]) == (303, "/entrar")
    _login(client, "bia@x.com")
    participant = _check_in(client, event, ticket.code.value)
    assert participant.status_code == 403
    _login(client, "outro@x.com")
    stranger = [_check_in(client, event, code) for code in (ticket.code.value, "ZZZZZZZZ", "")]
    missing = client.post("/organizador/eventos/abc/check-in", data={"code": ticket.code.value})
    assert {response.status_code for response in stranger} == {404}
    assert {response.text for response in stranger} == {missing.text}

    for response in (visitor, participant, *stranger):
        assert "Show" not in response.text
        assert ticket.code.value not in response.text
        assert not [message for message in MESSAGES if message in response.text]
    assert _checked_in(database) == 0


def test_twenty_requests_at_once_admit_exactly_one(
    config: Config,
    client: TestClient,
    database: Engine,
    publish_event: Callable[[int], Event],
    sell: Callable[..., Ticket],
) -> None:
    event = publish_event(5)
    _login(client)
    cookies = {SESSION_COOKIE: client.cookies[SESSION_COOKIE]}

    async def burst(code: str) -> Counter[tuple[int, str]]:
        transport = ASGITransport(build_app(config))
        async with AsyncClient(
            transport=transport, base_url="http://catraca", cookies=cookies
        ) as http:
            path = f"{_manage(event)}/check-in"
            responses = await asyncio.gather(
                *(http.post(path, data={"code": code}) for _ in range(20))
            )
        return Counter(_answer(response) for response in responses)

    for admitted in range(1, 6):
        assert asyncio.run(burst(sell(event).code.value)) == {(200, ADMITTED): 1, (409, USED): 19}
        assert _checked_in(database) == admitted
