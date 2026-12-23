from domain.user.role_vo import Role
from infra.http.session_cookie import start_session_header
from infra.http.types import HttpRequest, HttpResponse, redirect
from usecase.user.authenticate_user_dto import AuthenticateUserInput
from usecase.user.authenticate_user_usecase import AuthenticateUserUseCase


class AuthenticateUserHandler:
    def __init__(self, authenticate_user: AuthenticateUserUseCase) -> None:
        self._authenticate_user = authenticate_user

    def handle(self, req: HttpRequest) -> HttpResponse:
        output = self._authenticate_user.execute(
            AuthenticateUserInput(
                email=req.form.get("email", ""), password=req.form.get("password", "")
            )
        )
        home = "/organizador" if output.role is Role.ORGANIZER else "/"
        return redirect(home, start_session_header(output.session_token))
