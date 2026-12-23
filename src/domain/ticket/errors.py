from domain._shared.errors import ConflictError, DomainError, NotFoundError


class InvalidTicketCodeError(DomainError):
    """Texto que nao pode ser um codigo. No check-in equivale a codigo inexistente (R10)."""

    code = "INVALID_TICKET_CODE"

    def __init__(self) -> None:
        super().__init__("Ingresso inválido para este evento")


class TicketCodeTakenError(ConflictError):
    """O codigo sorteado ja existe. A compra sorteia outro; nao chega ao usuario."""

    code = "TICKET_CODE_TAKEN"

    def __init__(self) -> None:
        super().__init__("Não foi possível gerar o código do ingresso. Tente de novo")


class TicketNotFoundError(NotFoundError):
    code = "TICKET_NOT_FOUND"

    def __init__(self) -> None:
        super().__init__("Ingresso não encontrado")


class TicketNotPendingError(ConflictError):
    code = "TICKET_NOT_PENDING"

    def __init__(self) -> None:
        super().__init__("O ingresso não está pendente")


class TicketNotConfirmedError(ConflictError):
    code = "TICKET_NOT_CONFIRMED"

    def __init__(self) -> None:
        super().__init__("Ingresso não confirmado")


class TicketAlreadyUsedError(ConflictError):
    code = "TICKET_ALREADY_USED"

    def __init__(self) -> None:
        super().__init__("Ingresso já utilizado")
