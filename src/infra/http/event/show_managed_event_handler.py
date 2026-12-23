from infra.http.manage_section import ManageSection
from infra.http.types import HttpRequest, HttpResponse
from infra.http.views import Views
from usecase.event.get_managed_event_dto import GetManagedEventInput
from usecase.event.get_managed_event_usecase import GetManagedEventUseCase


class ShowManagedEventHandler:
    """Pagina de gestao: dados do evento e as secoes que cada feature acrescenta na composicao.

    Os POSTs das secoes a reexibem com `form_error` (FormErrorMiddleware) ou `notice`.
    """

    def __init__(self, views: Views, get_event: GetManagedEventUseCase) -> None:
        self._views = views
        self._get_event = get_event
        self._sections: list[ManageSection] = []

    def add_section(self, section: ManageSection) -> None:
        self._sections.append(section)

    def handle(self, req: HttpRequest) -> HttpResponse:
        event = self._get_event.execute(GetManagedEventInput(req.actor_id, req.params["event_id"]))
        sections = [
            {"template": section.template, "data": section.load(event)}
            for section in self._sections
        ]
        return HttpResponse(
            200,
            self._views.render("organizer/event_manage.html", req, event=event, sections=sections),
        )
