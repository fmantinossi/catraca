from compose_shared import Shared
from infra.http.middleware.partner_api_middleware import PartnerApiMiddleware
from infra.http.partner.list_partner_events_handler import ListPartnerEventsHandler
from infra.http.partner.partner_routes import partner_routes
from infra.http.route import HttpRoute
from infra.queries.event.event_sqlalchemy_queries import EventSqlAlchemyQueries
from usecase.event.list_storefront_events_usecase import ListStorefrontEventsUseCase


def compose_partner_api(shared: Shared) -> PartnerApiMiddleware:
    return PartnerApiMiddleware(shared.config.partner_api_key)


def compose_partner(shared: Shared) -> list[HttpRoute]:
    list_events = ListStorefrontEventsUseCase(EventSqlAlchemyQueries(shared.engine), shared.clock)
    return partner_routes(list_events=ListPartnerEventsHandler(list_events))
