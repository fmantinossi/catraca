"""Encaixe das secoes de outras features na pagina de gestao."""

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from domain.event.errors import EventNotFoundError
from domain.event.event_entity import Event
from domain.event.event_queries import EventView
from domain.user.role_vo import Role
from domain.user.user_id_vo import UserId
from infra.http.event.show_managed_event_handler import ShowManagedEventHandler
from infra.http.manage_section import ManageSection
from infra.http.types import HttpRequest
from infra.http.views import Views
from infra.queries.event.event_in_memory_queries import EventInMemoryQueries
from infra.repository.event.event_in_memory_repository import EventInMemoryRepository
from infra.repository.ticket.ticket_in_memory_repository import TicketInMemoryRepository
from usecase.event.get_managed_event_usecase import GetManagedEventUseCase
from usecase.user.get_session_user_dto import SessionUserOutput


@pytest.fixture
def event() -> Event:
    return Event.create(
        organizer_id=UserId.generate(),
        name="Show",
        starts_at="2030-02-01T20:00",
        venue="Bar",
        capacity="2",
        price="100",
        now=datetime(2030, 1, 1, tzinfo=UTC),
    )


@pytest.fixture
def page(tmp_path: Path, event: Event) -> ShowManagedEventHandler:
    organizer = tmp_path / "organizer"
    organizer.mkdir()
    (organizer / "event_manage.html").write_text(
        "{{ notice }}|{% for section in sections %}{% include section.template %}{% endfor %}"
    )
    (tmp_path / "a.html").write_text("A:{{ event.name }};")
    (tmp_path / "b.html").write_text("B:{{ section.data.total }};")
    repository = EventInMemoryRepository()
    repository.save(event)
    get_event = GetManagedEventUseCase(EventInMemoryQueries(repository, TicketInMemoryRepository()))
    return ShowManagedEventHandler(Views(tmp_path), get_event)


def _request(event: Event, actor: UserId) -> HttpRequest:
    return HttpRequest(
        method="GET",
        path="/",
        params={"event_id": event.id.value},
        user=SessionUserOutput(id=actor.value, name="A", email="a@x.com", role=Role.ORGANIZER),
    )


def test_sections_appear_in_order_with_their_own_data_and_the_notice(
    page: ShowManagedEventHandler, event: Event
) -> None:
    page.add_section(ManageSection("a.html"))
    page.add_section(ManageSection("b.html", lambda view: {"total": view.capacity * 10}))

    response = page.handle(replace(_request(event, event.organizer_id), notice="Entrada liberada"))

    assert (response.status, response.body) == (200, "Entrada liberada|A:Show;B:20;")


def test_section_data_is_not_loaded_for_a_foreign_event(
    page: ShowManagedEventHandler, event: Event
) -> None:
    loaded: list[EventView] = []
    page.add_section(ManageSection("a.html", loaded.append))

    with pytest.raises(EventNotFoundError):
        page.handle(_request(event, UserId.generate()))
    assert loaded == []
