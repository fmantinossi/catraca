from domain.event.errors import EventNotFoundError
from domain.event.event_id_vo import EventId
from domain.ticket.ticket_queries import EventDashboard, TicketQueries
from domain.user.user_id_vo import UserId
from usecase.event.get_event_dashboard_dto import GetEventDashboardInput


class GetEventDashboardUseCase:
    """Painel do evento em qualquer estado (R12), so para o dono."""

    def __init__(self, tickets: TicketQueries) -> None:
        self._tickets = tickets

    def execute(self, data: GetEventDashboardInput) -> EventDashboard:
        dashboard = self._tickets.event_dashboard(
            EventId.create(data.event_id), UserId.create(data.actor_id)
        )
        if dashboard is None:
            raise EventNotFoundError
        return dashboard
