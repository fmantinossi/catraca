from sqlalchemy import Engine, Select, case, delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from domain.event.event_id_vo import EventId
from domain.ticket.errors import TicketCodeTakenError
from domain.ticket.ticket_code_vo import TicketCode
from domain.ticket.ticket_entity import Ticket
from domain.ticket.ticket_id_vo import TicketId
from domain.ticket.ticket_status_vo import TicketStatus
from infra.persistence.ticket_tables import tickets
from infra.persistence.transaction_context import current_connection
from infra.repository.ticket.ticket_mapper import TicketMapper


class TicketSqlAlchemyRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def find_by_id(self, ticket_id: TicketId) -> Ticket | None:
        return self._find(select(tickets).where(tickets.c.id == ticket_id.value))

    def find_by_id_for_update(self, ticket_id: TicketId) -> Ticket | None:
        return self._find(select(tickets).where(tickets.c.id == ticket_id.value).with_for_update())

    def find_by_code_for_update(self, event_id: EventId, code: TicketCode) -> Ticket | None:
        return self._find(
            select(tickets)
            .where(tickets.c.code == code.value, tickets.c.event_id == event_id.value)
            .with_for_update()
        )

    def save(self, ticket: Ticket) -> None:
        row = TicketMapper.to_row(ticket)
        statement = (
            insert(tickets).values(row).on_conflict_do_update(index_elements=["id"], set_=row)
        )
        try:
            with current_connection(self._engine) as connection:
                connection.execute(statement)
        except IntegrityError as error:
            if "uq_tickets_code" in str(error.orig):
                raise TicketCodeTakenError from error
            raise

    def cancel_all_of_event(self, event_id: EventId) -> None:
        # Um comando so, sem carregar os ingressos. Um teste compara com as transicoes de Ticket.
        after_cancellation = {
            TicketStatus.CONFIRMED.value: TicketStatus.REFUNDED.value,
            TicketStatus.PENDING.value: TicketStatus.CANCELLED.value,
        }
        statement = (
            update(tickets)
            .where(tickets.c.event_id == event_id.value, tickets.c.status.in_(after_cancellation))
            .values(status=case(after_cancellation, value=tickets.c.status))
        )
        with current_connection(self._engine) as connection:
            connection.execute(statement)

    def delete(self, ticket_id: TicketId) -> None:
        with current_connection(self._engine) as connection:
            connection.execute(delete(tickets).where(tickets.c.id == ticket_id.value))

    def _find(self, statement: Select[*tuple[object, ...]]) -> Ticket | None:
        with current_connection(self._engine) as connection:
            row = connection.execute(statement).mappings().one_or_none()
        return None if row is None else TicketMapper.to_domain(row)
