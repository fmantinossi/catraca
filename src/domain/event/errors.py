from domain._shared.errors import ConflictError, DomainError, NotFoundError


class InvalidEventNameError(DomainError):
    code = "INVALID_EVENT_NAME"
    field = "name"

    def __init__(self) -> None:
        super().__init__("Informe um nome com até 120 caracteres")


class InvalidVenueError(DomainError):
    code = "INVALID_VENUE"
    field = "venue"

    def __init__(self) -> None:
        super().__init__("Informe um local com até 200 caracteres")


class InvalidStartsAtError(DomainError):
    code = "INVALID_STARTS_AT"
    field = "starts_at"

    def __init__(self) -> None:
        super().__init__("Informe a data e a hora de início")


class StartsAtInPastError(DomainError):
    code = "STARTS_AT_IN_PAST"
    field = "starts_at"

    def __init__(self) -> None:
        super().__init__("A data de início precisa estar no futuro")


class InvalidCapacityError(DomainError):
    code = "INVALID_CAPACITY"
    field = "capacity"

    def __init__(self) -> None:
        super().__init__("A lotação precisa ser um número inteiro entre 1 e 1000000")


class InvalidPriceError(DomainError):
    code = "INVALID_PRICE"
    field = "price"

    def __init__(self) -> None:
        super().__init__(
            "Informe um preço maior que zero, como 100,00 ou 1.234,56, até R$ 1.000.000,00"
        )


class EventNotFoundError(NotFoundError):
    """Evento inexistente ou de outro organizador: quem pergunta nao sabe qual dos dois."""

    code = "EVENT_NOT_FOUND"

    def __init__(self) -> None:
        super().__init__("Evento não encontrado")


class EventAlreadyPublishedError(ConflictError):
    code = "EVENT_ALREADY_PUBLISHED"

    def __init__(self) -> None:
        super().__init__("O evento já está publicado")


class EventCancelledError(ConflictError):
    code = "EVENT_CANCELLED"

    def __init__(self) -> None:
        super().__init__("Evento cancelado")
