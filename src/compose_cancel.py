from compose_shared import Shared
from infra.http.event.cancel_event_handler import CancelEventHandler
from infra.http.event.cancel_routes import cancel_routes
from infra.http.event.show_managed_event_handler import ShowManagedEventHandler
from infra.http.manage_section import ManageSection
from infra.http.route import HttpRoute
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from usecase.event.cancel_event_usecase import CancelEventUseCase


def compose_cancel(shared: Shared, manage_page: ShowManagedEventHandler) -> list[HttpRoute]:
    manage_page.add_section(ManageSection("organizer/manage/cancel.html"))
    cancel_event = CancelEventUseCase(
        shared.unit_of_work,
        EventSqlAlchemyRepository(shared.engine),
        TicketSqlAlchemyRepository(shared.engine),
    )
    return cancel_routes(manage_page=manage_page, cancel_event=CancelEventHandler(cancel_event))
