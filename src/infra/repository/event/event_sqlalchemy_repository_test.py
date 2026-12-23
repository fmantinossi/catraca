from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine, select, text, update
from sqlalchemy.exc import IntegrityError, OperationalError

from domain._shared.pagination import PageInput
from domain.event.event_entity import Event
from domain.event.event_id_vo import EventId
from domain.event.event_status_vo import EventStatus
from domain.user.user_entity import User
from infra.persistence.event_tables import events
from infra.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from infra.queries.event.event_sqlalchemy_queries import EventSqlAlchemyQueries
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.user.user_sqlalchemy_repository import UserSqlAlchemyRepository

NOW = datetime(2030, 1, 1, tzinfo=UTC)


def _organizer(database: Engine, email: str = "a@x.com") -> User:
    user = User.create(name="A", email=email, password="segredo123", now=NOW)
    UserSqlAlchemyRepository(database).save(user)
    return user


def _event(owner: User, name: str = "Show", day: int = 1, now: datetime = NOW) -> Event:
    return Event.create(
        organizer_id=owner.id,
        name=name,
        starts_at=f"2030-02-{day:02}T20:00",
        venue="Bar",
        capacity="2",
        price="100",
        now=now,
    )


def test_event_survives_the_round_trip_and_updates(database: Engine) -> None:
    repository = EventSqlAlchemyRepository(database)
    event = _event(_organizer(database))
    repository.save(event)
    event.publish(NOW)
    repository.save(event)

    found = repository.find_by_id(event.id)

    assert found is not None
    assert (found.id, found.organizer_id, found.name, found.venue) == (
        event.id,
        event.organizer_id,
        "Show",
        "Bar",
    )
    assert (found.starts_at, found.capacity, found.price) == (
        event.starts_at,
        event.capacity,
        event.price,
    )
    assert (found.status, found.created_at) == (EventStatus.PUBLISHED, NOW)

    repository.delete(event.id)
    assert repository.find_by_id(event.id) is None


def test_reading_for_update_locks_the_event_until_the_transaction_ends(database: Engine) -> None:
    repository = EventSqlAlchemyRepository(database)
    event = _event(_organizer(database))
    repository.save(event)

    def is_locked() -> bool:
        with database.connect() as other:
            try:
                other.execute(select(events.c.id).with_for_update(nowait=True))
            except OperationalError:
                return True
            return False

    def work() -> bool:
        assert repository.find_by_id_for_update(event.id) is not None
        return is_locked()

    assert SqlAlchemyUnitOfWork(database).run(work)
    assert not is_locked()


@pytest.mark.parametrize(
    "invalid", [{"capacity": 0}, {"price_cents": 0}, {"status": "inventado"}]
)
def test_database_refuses_invalid_values(database: Engine, invalid: dict[str, object]) -> None:
    EventSqlAlchemyRepository(database).save(_event(_organizer(database)))

    with pytest.raises(IntegrityError), database.begin() as connection:
        connection.execute(update(events).values(invalid))


def test_lists_are_filtered_ordered_and_paginated(database: Engine) -> None:
    repository, queries = EventSqlAlchemyRepository(database), EventSqlAlchemyQueries(database)
    owner, other = _organizer(database), _organizer(database, "b@x.com")
    late, early = _event(owner, "Tarde", day=9), _event(owner, "Cedo", day=2)
    draft = _event(owner, "Rascunho", now=datetime(2030, 1, 2, tzinfo=UTC))
    foreign = _event(other, "Alheio", day=5)
    for event in (late, early, foreign):
        event.publish(NOW)
    for event in (late, early, draft, foreign):
        repository.save(event)

    first = queries.list_on_sale(NOW, PageInput(page=1, page_size=2))
    second = queries.list_on_sale(NOW, PageInput(page=2, page_size=2))
    owned = queries.list_by_organizer(owner.id, PageInput(page=1, page_size=10))

    assert [event.name for event in first.items] == ["Cedo", "Alheio"]
    assert [event.name for event in second.items] == ["Tarde"]
    assert (first.total, first.has_next, second.has_next) == (3, True, False)
    assert owned.items[0].name == "Rascunho"
    assert {event.name for event in owned.items} == {"Rascunho", "Cedo", "Tarde"}


def test_details_respect_owner_and_status(database: Engine) -> None:
    repository, queries = EventSqlAlchemyRepository(database), EventSqlAlchemyQueries(database)
    owner, other = _organizer(database), _organizer(database, "b@x.com")
    event = _event(owner)
    repository.save(event)

    assert queries.detail_for_organizer(event.id, owner.id) is not None
    assert queries.detail_for_organizer(event.id, other.id) is None
    assert queries.detail_for_organizer(EventId.generate(), owner.id) is None
    assert queries.on_sale_detail(event.id, NOW) is None

    event.publish(NOW)
    repository.save(event)
    assert queries.on_sale_detail(event.id, NOW) is not None

    with database.begin() as connection:
        connection.execute(text("UPDATE events SET status = 'cancelled'"))
    assert queries.on_sale_detail(event.id, NOW) is None


@pytest.mark.parametrize("status", EventStatus)
@pytest.mark.parametrize("microseconds", [-1, 0, 1])
def test_queries_and_entity_agree_on_what_is_on_sale(
    database: Engine, status: EventStatus, microseconds: int
) -> None:
    repository, queries = EventSqlAlchemyRepository(database), EventSqlAlchemyQueries(database)
    event = _event(_organizer(database))
    repository.save(event)
    with database.begin() as connection:
        connection.execute(update(events).values(status=status.value))
    saved = repository.find_by_id(event.id)
    assert saved is not None
    now = saved.starts_at.value + timedelta(microseconds=microseconds)

    on_sale = saved.is_on_sale(now)

    assert on_sale == (status is EventStatus.PUBLISHED and microseconds < 0)
    assert (queries.on_sale_detail(event.id, now) is not None) == on_sale
    listed = queries.list_on_sale(now, PageInput(page=1, page_size=10))
    assert (len(listed.items), listed.total) == ((1, 1) if on_sale else (0, 0))
    # A gestao nao depende disso.
    assert queries.detail_for_organizer(event.id, event.organizer_id) is not None
