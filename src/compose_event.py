from compose_shared import Shared
from infra.http.event.create_event_handler import CreateEventHandler
from infra.http.event.edit_event_handler import EditEventHandler
from infra.http.event.event_routes import event_routes
from infra.http.event.publish_event_handler import PublishEventHandler
from infra.http.event.show_managed_event_handler import ShowManagedEventHandler
from infra.http.event.show_new_event_form_handler import ShowNewEventFormHandler
from infra.http.event.show_organizer_events_handler import ShowOrganizerEventsHandler
from infra.http.event.show_storefront_event_handler import ShowStorefrontEventHandler
from infra.http.event.show_storefront_handler import ShowStorefrontHandler
from infra.http.manage_section import ManageSection
from infra.http.route import HttpRoute
from infra.queries.event.event_sqlalchemy_queries import EventSqlAlchemyQueries
from infra.queries.ticket.ticket_sqlalchemy_queries import TicketSqlAlchemyQueries
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from usecase.event.create_event_usecase import CreateEventUseCase
from usecase.event.edit_event_usecase import EditEventUseCase
from usecase.event.get_managed_event_usecase import GetManagedEventUseCase
from usecase.event.get_storefront_event_usecase import GetStorefrontEventUseCase
from usecase.event.list_organizer_events_usecase import ListOrganizerEventsUseCase
from usecase.event.list_storefront_events_usecase import ListStorefrontEventsUseCase
from usecase.event.publish_event_usecase import PublishEventUseCase


def compose_manage_page(shared: Shared) -> ShowManagedEventHandler:
    queries = EventSqlAlchemyQueries(shared.engine)
    return ShowManagedEventHandler(shared.views, GetManagedEventUseCase(queries))


def compose_event(shared: Shared, manage_page: ShowManagedEventHandler) -> list[HttpRoute]:
    events = EventSqlAlchemyRepository(shared.engine)
    queries = EventSqlAlchemyQueries(shared.engine)
    ticket_queries = TicketSqlAlchemyQueries(shared.engine)
    manage_page.add_section(ManageSection("organizer/manage/publish.html"))
    manage_page.add_section(ManageSection("organizer/manage/edit.html"))
    return event_routes(
        show_storefront=ShowStorefrontHandler(
            shared.views, ListStorefrontEventsUseCase(queries, shared.clock)
        ),
        show_storefront_event=ShowStorefrontEventHandler(
            shared.views, GetStorefrontEventUseCase(queries, shared.clock)
        ),
        show_organizer_events=ShowOrganizerEventsHandler(
            shared.views, ListOrganizerEventsUseCase(queries)
        ),
        show_new_event_form=ShowNewEventFormHandler(shared.views),
        create_event=CreateEventHandler(CreateEventUseCase(events, shared.clock)),
        show_managed_event=manage_page,
        edit_event=EditEventHandler(
            EditEventUseCase(shared.unit_of_work, events, ticket_queries, shared.clock)
        ),
        publish_event=PublishEventHandler(
            PublishEventUseCase(shared.unit_of_work, events, shared.clock)
        ),
    )
