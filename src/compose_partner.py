from compose_shared import Shared
from compose_ticket import compose_purchase
from infra.http.middleware.partner_api_middleware import PartnerApiMiddleware
from infra.http.partner.get_partner_ticket_handler import GetPartnerTicketHandler
from infra.http.partner.list_partner_events_handler import ListPartnerEventsHandler
from infra.http.partner.partner_routes import partner_routes
from infra.http.partner.purchase_partner_ticket_handler import PurchasePartnerTicketHandler
from infra.http.route import HttpRoute
from infra.queries.event.event_sqlalchemy_queries import EventSqlAlchemyQueries
from infra.queries.ticket.ticket_sqlalchemy_queries import TicketSqlAlchemyQueries
from usecase.event.list_storefront_events_usecase import ListStorefrontEventsUseCase
from usecase.ticket.get_partner_ticket_usecase import GetPartnerTicketUseCase


def compose_partner_api(shared: Shared) -> PartnerApiMiddleware:
    return PartnerApiMiddleware(shared.config.partner_api_key)


def compose_partner(shared: Shared) -> list[HttpRoute]:
    list_events = ListStorefrontEventsUseCase(EventSqlAlchemyQueries(shared.engine), shared.clock)
    get_ticket = GetPartnerTicketUseCase(TicketSqlAlchemyQueries(shared.engine))
    return partner_routes(
        list_events=ListPartnerEventsHandler(list_events),
        purchase_ticket=PurchasePartnerTicketHandler(compose_purchase(shared)),
        get_ticket=GetPartnerTicketHandler(get_ticket),
    )
