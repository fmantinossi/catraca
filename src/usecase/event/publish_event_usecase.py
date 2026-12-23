from collections.abc import Callable
from datetime import datetime

from domain._shared.unit_of_work import UnitOfWork
from domain.event.errors import EventNotFoundError
from domain.event.event_id_vo import EventId
from domain.event.event_repository import EventRepository
from domain.user.user_id_vo import UserId
from usecase.event.publish_event_dto import PublishEventInput


class PublishEventUseCase:
    def __init__(
        self, unit_of_work: UnitOfWork, events: EventRepository, clock: Callable[[], datetime]
    ) -> None:
        self._unit_of_work = unit_of_work
        self._events = events
        self._clock = clock

    def execute(self, data: PublishEventInput) -> None:
        def work() -> None:
            event = self._events.find_by_id_for_update(EventId.create(data.event_id))
            if event is None or not event.is_owned_by(UserId.create(data.actor_id)):
                raise EventNotFoundError
            event.publish(self._clock())
            self._events.save(event)

        self._unit_of_work.run(work)
