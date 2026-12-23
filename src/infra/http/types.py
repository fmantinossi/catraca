"""Tipos HTTP proprios: handlers nao conhecem o framework."""

from collections.abc import Mapping
from dataclasses import dataclass, field

from domain._shared.errors import AppError, UnauthenticatedError
from usecase.user.get_session_user_dto import SessionUserOutput


@dataclass(frozen=True, slots=True)
class SectionMessage:
    """Resposta de uma acao da gestao, mostrada dentro da secao `section`, e nao no topo."""

    section: str
    text: str
    success: bool


@dataclass(frozen=True, slots=True)
class HttpRequest:
    method: str
    path: str
    params: Mapping[str, str] = field(default_factory=dict)
    query: Mapping[str, str] = field(default_factory=dict)
    headers: Mapping[str, str] = field(default_factory=dict)
    cookies: Mapping[str, str] = field(default_factory=dict)
    # Corpo cru e, quando o tipo e application/x-www-form-urlencoded, os campos.
    body: bytes = b""
    form: Mapping[str, str] = field(default_factory=dict)
    # Preenchido pelo SessionMiddleware.
    user: SessionUserOutput | None = None
    # Preenchido pelo FormErrorMiddleware ao reexibir a pagina do formulario.
    form_error: AppError | None = None
    # Mensagem de sucesso, preenchida por um POST que reexibe a pagina em vez de redirecionar.
    notice: str | None = None
    # Como `notice`, mas para uma secao da gestao, que decide onde mostrar.
    section_message: SectionMessage | None = None

    @property
    def actor(self) -> SessionUserOutput:
        """Quem fez a requisicao, para rotas que exigem sessao."""
        if self.user is None:
            raise UnauthenticatedError
        return self.user

    @property
    def actor_id(self) -> str:
        return self.actor.id


@dataclass(frozen=True, slots=True)
class HttpResponse:
    """`body` em texto vira HTML; em dicionario ou lista, JSON."""

    status: int
    body: str | Mapping[str, object] | list[object] = ""
    headers: Mapping[str, str] = field(default_factory=dict)


def redirect(location: str, headers: Mapping[str, str] | None = None) -> HttpResponse:
    """303: depois de um POST, o navegador abre `location` com GET."""
    return HttpResponse(303, headers={"Location": location, **(headers or {})})
