from compose_shared import Shared
from infra.gateway.sqlalchemy_database_health_gateway import SqlAlchemyDatabaseHealthGateway
from infra.http.health.get_health_handler import GetHealthHandler
from infra.http.health.health_routes import health_routes
from infra.http.route import HttpRoute


def compose_health(shared: Shared) -> list[HttpRoute]:
    return health_routes(GetHealthHandler(SqlAlchemyDatabaseHealthGateway(shared.engine)))
