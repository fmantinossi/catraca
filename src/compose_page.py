from compose_shared import Shared
from infra.http.page.page_routes import page_routes
from infra.http.page.show_home_handler import ShowHomeHandler
from infra.http.page.show_organizer_area_handler import ShowOrganizerAreaHandler
from infra.http.route import HttpRoute


def compose_page(shared: Shared) -> list[HttpRoute]:
    return page_routes(
        show_home=ShowHomeHandler(shared.views),
        show_organizer_area=ShowOrganizerAreaHandler(shared.views),
    )
