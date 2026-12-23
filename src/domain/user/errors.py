from domain._shared.errors import ConflictError, DomainError


class InvalidNameError(DomainError):
    code = "INVALID_NAME"
    field = "name"

    def __init__(self) -> None:
        super().__init__("Informe um nome com até 120 caracteres")


class InvalidEmailError(DomainError):
    code = "INVALID_EMAIL"
    field = "email"

    def __init__(self) -> None:
        super().__init__("Informe um e-mail válido")


class WeakPasswordError(DomainError):
    code = "WEAK_PASSWORD"
    field = "password"

    def __init__(self) -> None:
        super().__init__("A senha precisa ter no mínimo 8 caracteres")


class EmailAlreadyRegisteredError(ConflictError):
    code = "EMAIL_ALREADY_REGISTERED"
    field = "email"

    def __init__(self) -> None:
        super().__init__("E-mail já cadastrado")


class InvalidCredentialsError(DomainError):
    """Nao diz se o erro foi no e-mail ou na senha."""

    code = "INVALID_CREDENTIALS"
    status = 401

    def __init__(self) -> None:
        super().__init__("E-mail ou senha inválidos")
