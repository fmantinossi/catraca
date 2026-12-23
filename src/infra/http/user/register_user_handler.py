from infra.http.session_cookie import start_session_header
from infra.http.types import HttpRequest, HttpResponse, redirect
from usecase.user.register_user_dto import RegisterUserInput
from usecase.user.register_user_usecase import RegisterUserUseCase


class RegisterUserHandler:
    """Le so nome, e-mail e senha: um papel enviado no formulario e ignorado."""

    def __init__(self, register_user: RegisterUserUseCase) -> None:
        self._register_user = register_user

    def handle(self, req: HttpRequest) -> HttpResponse:
        output = self._register_user.execute(
            RegisterUserInput(
                name=req.form.get("name", ""),
                email=req.form.get("email", ""),
                password=req.form.get("password", ""),
            )
        )
        return redirect("/", start_session_header(output.session_token))
