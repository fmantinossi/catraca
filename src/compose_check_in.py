from compose_shared import Shared
from infra.http.event.show_managed_event_handler import ShowManagedEventHandler
from infra.http.manage_section import ManageSection
from infra.http.route import HttpRoute
from infra.http.ticket.check_in_routes import check_in_routes
from infra.http.ticket.check_in_ticket_handler import CheckInTicketHandler
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from usecase.ticket.check_in_ticket_usecase import CheckInTicketUseCase


def compose_check_in(shared: Shared, manage_page: ShowManagedEventHandler) -> list[HttpRoute]:
    manage_page.add_section(ManageSection("organizer/manage/check_in.html"))
    check_in = CheckInTicketUseCase(
        shared.unit_of_work,
        EventSqlAlchemyRepository(shared.engine),
        TicketSqlAlchemyRepository(shared.engine),
        shared.clock,
    )
    return check_in_routes(check_in_ticket=CheckInTicketHandler(manage_page, check_in))
