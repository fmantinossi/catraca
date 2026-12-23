from domain._shared.errors import ForbiddenError, UnauthenticatedError
from domain.user.role_vo import Role
from infra.http.handler import Handler
from infra.http.types import HttpRequest, HttpResponse


class RoleMiddleware:
    """Envolve um handler e so o executa para o papel exigido.

    Visitante vai para o login; outro papel recebe 403. A posse do recurso (evento de outro
    organizador) nao se decide aqui, e sim no caso de uso.
    """

    def __init__(self, role: Role, handler: Handler) -> None:
        self._role = role
        self._handler = handler

    def handle(self, req: HttpRequest) -> HttpResponse:
        if req.user is None:
            raise UnauthenticatedError
        if req.user.role is not self._role:
            raise ForbiddenError
        return self._handler.handle(req)
