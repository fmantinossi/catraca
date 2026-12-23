from dataclasses import replace

from infra.http.session_cookie import SESSION_COOKIE
from infra.http.types import HttpRequest
from usecase.user.get_session_user_dto import GetSessionUserInput
from usecase.user.get_session_user_usecase import GetSessionUserUseCase


class SessionMiddleware:
    """Preenche `req.user` a partir do cookie. Roda antes de todo handler."""

    def __init__(self, get_session_user: GetSessionUserUseCase) -> None:
        self._get_session_user = get_session_user

    def identify(self, req: HttpRequest) -> HttpRequest:
        token = req.cookies.get(SESSION_COOKIE)
        if not token:
            return req
        return replace(req, user=self._get_session_user.execute(GetSessionUserInput(token)))
