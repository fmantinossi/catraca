from compose_shared import Shared
from infra.gateway.simulated_payment_gateway import SimulatedPaymentGateway
from infra.http.event.show_storefront_event_handler import ShowStorefrontEventHandler
from infra.http.route import HttpRoute
from infra.http.ticket.purchase_ticket_handler import PurchaseTicketHandler
from infra.http.ticket.show_my_tickets_handler import ShowMyTicketsHandler
from infra.http.ticket.ticket_routes import ticket_routes
from infra.queries.event.event_sqlalchemy_queries import EventSqlAlchemyQueries
from infra.queries.ticket.ticket_sqlalchemy_queries import TicketSqlAlchemyQueries
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.payment.charge_sqlalchemy_repository import ChargeSqlAlchemyRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from usecase.event.get_storefront_event_usecase import GetStorefrontEventUseCase
from usecase.ticket.list_my_tickets_usecase import ListMyTicketsUseCase
from usecase.ticket.purchase_ticket_usecase import PurchaseTicketUseCase


def compose_purchase(shared: Shared) -> PurchaseTicketUseCase:
    """A compra e a mesma em todos os canais de venda."""
    return PurchaseTicketUseCase(
        shared.unit_of_work,
        EventSqlAlchemyRepository(shared.engine),
        TicketSqlAlchemyRepository(shared.engine),
        TicketSqlAlchemyQueries(shared.engine),
        ChargeSqlAlchemyRepository(shared.engine),
        SimulatedPaymentGateway(shared.config.gateway_delay_scale),
        shared.clock,
    )


def compose_ticket(shared: Shared) -> list[HttpRoute]:
    get_event = GetStorefrontEventUseCase(EventSqlAlchemyQueries(shared.engine), shared.clock)
    list_tickets = ListMyTicketsUseCase(TicketSqlAlchemyQueries(shared.engine))
    return ticket_routes(
        show_event=ShowStorefrontEventHandler(shared.views, get_event),
        purchase_ticket=PurchaseTicketHandler(compose_purchase(shared)),
        show_my_tickets=ShowMyTicketsHandler(shared.views, list_tickets),
    )
