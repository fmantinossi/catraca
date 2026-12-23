from infra.http.session_cookie import SESSION_COOKIE, end_session_header
from infra.http.types import HttpRequest, HttpResponse, redirect
from usecase.user.end_session_dto import EndSessionInput
from usecase.user.end_session_usecase import EndSessionUseCase


class EndSessionHandler:
    def __init__(self, end_session: EndSessionUseCase) -> None:
        self._end_session = end_session

    def handle(self, req: HttpRequest) -> HttpResponse:
        self._end_session.execute(EndSessionInput(req.cookies.get(SESSION_COOKIE, "")))
        return redirect("/", end_session_header())
