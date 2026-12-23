from domain._shared.pagination import PageOutput
from domain.event.event_queries import EventQueries, EventView
from domain.user.user_id_vo import UserId
from usecase.event.list_organizer_events_dto import ListOrganizerEventsInput


class ListOrganizerEventsUseCase:
    def __init__(self, events: EventQueries) -> None:
        self._events = events

    def execute(self, data: ListOrganizerEventsInput) -> PageOutput[EventView]:
        return self._events.list_by_organizer(UserId.create(data.actor_id), data.page)
