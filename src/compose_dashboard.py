from compose_shared import Shared
from domain.event.event_queries import EventView
from domain.ticket.ticket_queries import EventDashboard
from infra.http.event.show_managed_event_handler import ShowManagedEventHandler
from infra.http.manage_section import ManageSection
from infra.queries.ticket.ticket_sqlalchemy_queries import TicketSqlAlchemyQueries
from usecase.event.get_event_dashboard_dto import GetEventDashboardInput
from usecase.event.get_event_dashboard_usecase import GetEventDashboardUseCase


def compose_dashboard(shared: Shared, manage_page: ShowManagedEventHandler) -> None:
    """So uma secao da gestao: o painel nao tem rota propria."""
    get_dashboard = GetEventDashboardUseCase(TicketSqlAlchemyQueries(shared.engine))

    def load(event: EventView) -> EventDashboard:
        # A pagina ja conferiu que `event` e de quem pediu; a consulta filtra pelo mesmo dono.
        return get_dashboard.execute(GetEventDashboardInput(event.organizer_id, event.id))

    manage_page.add_section(ManageSection("organizer/manage/dashboard.html", load))
