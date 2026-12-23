from datetime import datetime
from typing import Self

from domain.event.event_id_vo import EventId
from domain.event.price_vo import Price
from domain.ticket.errors import (
    TicketAlreadyUsedError,
    TicketNotConfirmedError,
    TicketNotPendingError,
)
from domain.ticket.ticket_code_vo import TicketCode
from domain.ticket.ticket_id_vo import TicketId
from domain.ticket.ticket_status_vo import TicketStatus
from domain.user.email_vo import Email
from domain.user.user_id_vo import UserId


class Ticket:
    """pending -> confirmed | declined | cancelled; confirmed -> refunded.

    Recusado, cancelado e estornado sao finais. Check-in nao e status: e uma marca no confirmado.
    """

    def __init__(
        self,
        ticket_id: TicketId,
        event_id: EventId,
        buyer_user_id: UserId | None,
        buyer_email: Email,
        code: TicketCode,
        status: TicketStatus,
        price_paid: Price,
        checked_in_at: datetime | None,
        created_at: datetime,
    ) -> None:
        self._id = ticket_id
        self._event_id = event_id
        self._buyer_user_id = buyer_user_id
        self._buyer_email = buyer_email
        self._code = code
        self._status = status
        self._price_paid = price_paid
        self._checked_in_at = checked_in_at
        self._created_at = created_at

    @classmethod
    def create(
        cls,
        *,
        event_id: EventId,
        buyer_user_id: UserId | None,
        buyer_email: Email,
        price: Price,
        now: datetime,
    ) -> Self:
        """Nasce pendente, com codigo proprio e o preco vigente. Sem conta: buyer_user_id=None."""
        return cls(
            TicketId.generate(),
            event_id,
            buyer_user_id,
            buyer_email,
            TicketCode.generate(),
            TicketStatus.PENDING,
            price,
            None,
            now,
        )

    @classmethod
    def restore(
        cls,
        *,
        ticket_id: str,
        event_id: str,
        buyer_user_id: str | None,
        buyer_email: str,
        code: str,
        status: str,
        price_paid_cents: int,
        checked_in_at: datetime | None,
        created_at: datetime,
    ) -> Self:
        return cls(
            TicketId.create(ticket_id),
            EventId.create(event_id),
            None if buyer_user_id is None else UserId.create(buyer_user_id),
            Email.restore(buyer_email),
            TicketCode.restore(code),
            TicketStatus.create(status),
            Price.restore(price_paid_cents),
            checked_in_at,
            created_at,
        )

    def confirm(self) -> None:
        self._leave_pending(TicketStatus.CONFIRMED)

    def decline(self) -> None:
        self._leave_pending(TicketStatus.DECLINED)

    def cancel(self) -> None:
        """Evento cancelado antes da resposta do gateway."""
        self._leave_pending(TicketStatus.CANCELLED)

    def refund(self) -> None:
        """Evento cancelado depois da confirmacao. A marca de check-in, se houver, fica."""
        self._ensure_confirmed()
        self._status = TicketStatus.REFUNDED

    def check_in(self, now: datetime) -> None:
        self._ensure_confirmed()
        if self._checked_in_at is not None:
            raise TicketAlreadyUsedError
        self._checked_in_at = now

    def _leave_pending(self, status: TicketStatus) -> None:
        if self._status is not TicketStatus.PENDING:
            raise TicketNotPendingError
        self._status = status

    def _ensure_confirmed(self) -> None:
        if self._status is not TicketStatus.CONFIRMED:
            raise TicketNotConfirmedError

    @property
    def id(self) -> TicketId:
        return self._id

    @property
    def event_id(self) -> EventId:
        return self._event_id

    @property
    def buyer_user_id(self) -> UserId | None:
        return self._buyer_user_id

    @property
    def buyer_email(self) -> Email:
        return self._buyer_email

    @property
    def code(self) -> TicketCode:
        return self._code

    @property
    def status(self) -> TicketStatus:
        return self._status

    @property
    def price_paid(self) -> Price:
        return self._price_paid

    @property
    def checked_in_at(self) -> datetime | None:
        return self._checked_in_at

    @property
    def created_at(self) -> datetime:
        return self._created_at
