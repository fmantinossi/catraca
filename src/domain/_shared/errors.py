"""Hierarquia de erros. As mensagens aparecem na interface, por isso em portugues."""

from typing import ClassVar


class AppError(Exception):
    code: ClassVar[str]
    status: ClassVar[int]
    # Campo do formulario ao qual a mensagem se refere, quando houver.
    field: ClassVar[str | None] = None

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class DomainError(AppError):
    """Invariante violada."""

    status = 422


class NotFoundError(AppError):
    """Recurso inexistente ou que o usuario nao pode saber que existe."""

    status = 404


class ConflictError(AppError):
    """Conflito com o estado atual."""

    status = 409


class UnauthenticatedError(AppError):
    code = "UNAUTHENTICATED"
    status = 401

    def __init__(self) -> None:
        super().__init__("Entre na sua conta para continuar")


class ForbiddenError(AppError):
    code = "FORBIDDEN"
    status = 403

    def __init__(self) -> None:
        super().__init__("Você não tem acesso a esta página")


class InvalidIdError(NotFoundError):
    """Id mal formado nunca aponta para um recurso: 404, como um id inexistente."""

    code = "INVALID_ID"

    def __init__(self) -> None:
        super().__init__("Identificador inválido")
