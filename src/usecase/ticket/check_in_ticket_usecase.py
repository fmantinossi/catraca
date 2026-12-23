from collections.abc import Callable
from datetime import datetime

from domain._shared.unit_of_work import UnitOfWork
from domain.event.errors import EventNotFoundError
from domain.event.event_id_vo import EventId
from domain.event.event_repository import EventRepository
from domain.event.event_status_vo import EventStatus
from domain.ticket.errors import (
    InvalidTicketCodeError,
    TicketAlreadyUsedError,
    TicketNotConfirmedError,
)
from domain.ticket.ticket_code_vo import TicketCode
from domain.ticket.ticket_repository import TicketRepository
from domain.user.user_id_vo import UserId
from usecase.ticket.check_in_ticket_dto import CheckInResult, CheckInTicketInput


class CheckInTicketUseCase:
    """Decide a entrada (R10). A data de inicio nao importa: evento ja iniciado recebe gente."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        events: EventRepository,
        tickets: TicketRepository,
        clock: Callable[[], datetime],
    ) -> None:
        self._unit_of_work = unit_of_work
        self._events = events
        self._tickets = tickets
        self._clock = clock

    def execute(self, data: CheckInTicketInput) -> CheckInResult:
        def work() -> CheckInResult:
            event = self._events.find_by_id_for_update(EventId.create(data.event_id))
            if event is None or not event.is_owned_by(UserId.create(data.actor_id)):
                raise EventNotFoundError
            try:
                code = TicketCode.create(data.code)
            except InvalidTicketCodeError:
                return CheckInResult.INVALID_CODE
            # Travado: uma leitura simultanea do mesmo codigo espera e ve a marca desta.
            ticket = self._tickets.find_by_code_for_update(event.id, code)
            if ticket is None:
                return CheckInResult.INVALID_CODE
            if event.status is EventStatus.CANCELLED:
                return CheckInResult.EVENT_CANCELLED
            try:
                ticket.check_in(self._clock())
            except TicketNotConfirmedError:
                return CheckInResult.NOT_CONFIRMED
            except TicketAlreadyUsedError:
                return CheckInResult.ALREADY_USED
            self._tickets.save(ticket)
            return CheckInResult.ADMITTED

        return self._unit_of_work.run(work)
