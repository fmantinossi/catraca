from collections.abc import Callable
from datetime import datetime

from domain._shared.unit_of_work import UnitOfWork
from domain.event.errors import EventNotAvailableError
from domain.event.event_id_vo import EventId
from domain.event.event_repository import EventRepository
from domain.payment.card_number_vo import CardNumber
from domain.payment.charge_repository import ChargeRepository
from domain.payment.payment_gateway import PaymentGateway
from domain.ticket.errors import TicketCodeTakenError
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_queries import TicketQueries
from domain.ticket.ticket_repository import TicketRepository
from domain.user.email_vo import Email
from domain.user.user_id_vo import UserId
from usecase.ticket.purchase_ticket_dto import PurchaseTicketInput, PurchaseTicketOutput

_CODE_ATTEMPTS = 5


class PurchaseTicketUseCase:
    """Compra de um ingresso, igual para a vitrine e para a API.

    Recusas, nesta ordem:
    1. InvalidCardNumberError ou InvalidEmailError (DomainError): dados invalidos;
    2. NotFoundError: evento inexistente, id mal formado ou fora de venda (Event.is_on_sale);
    3. SoldOutError: sem vaga.
    """

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        events: EventRepository,
        tickets: TicketRepository,
        ticket_queries: TicketQueries,
        charges: ChargeRepository,
        gateway: PaymentGateway,
        clock: Callable[[], datetime],
    ) -> None:
        self._unit_of_work = unit_of_work
        self._events = events
        self._tickets = tickets
        self._ticket_queries = ticket_queries
        self._charges = charges
        self._gateway = gateway
        self._clock = clock

    def execute(self, data: PurchaseTicketInput) -> PurchaseTicketOutput:
        card = CardNumber.create(data.card_number)
        email = Email.create(data.buyer_email)
        event_id = EventId.create(data.event_id)
        user_id = None if data.buyer_user_id is None else UserId.create(data.buyer_user_id)

        def work() -> Ticket:
            # O lock vem antes da contagem, e a contagem e outro comando: assim ela enxerga o
            # que a transacao anterior gravou, e nenhuma outra compra passa ate o commit (R07).
            event = self._events.find_by_id_for_update(event_id)
            if event is None:
                raise EventNotAvailableError
            now = self._clock()
            event.ensure_can_sell(self._ticket_queries.count_occupied(event_id), now)
            ticket = Ticket.create(
                event_id=event_id,
                buyer_user_id=user_id,
                buyer_email=email,
                price=event.price,
                now=now,
            )
            self._tickets.save(ticket)
            self._charges.save(self._gateway.request_charge(ticket.id, card, now))
            return ticket

        ticket = self._run_with_new_code_on_collision(work)
        return PurchaseTicketOutput(ticket_id=ticket.id.value, code=ticket.code.value)

    def _run_with_new_code_on_collision(self, work: Callable[[], Ticket]) -> Ticket:
        """A colisao desfaz a transacao; a nova tentativa refaz tudo, inclusive o lock."""
        for _ in range(_CODE_ATTEMPTS - 1):
            try:
                return self._unit_of_work.run(work)
            except TicketCodeTakenError:
                continue
        return self._unit_of_work.run(work)
