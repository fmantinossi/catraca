from domain._shared.errors import DomainError


class InvalidCardNumberError(DomainError):
    code = "INVALID_CARD_NUMBER"
    field = "card_number"

    def __init__(self) -> None:
        super().__init__("O cartão precisa ter 16 dígitos")
