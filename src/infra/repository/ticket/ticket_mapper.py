from sqlalchemy import RowMapping

from domain.ticket.ticket_entity import Ticket


class TicketMapper:
    @staticmethod
    def to_domain(row: RowMapping) -> Ticket:
        return Ticket.restore(
            ticket_id=row["id"],
            event_id=row["event_id"],
            buyer_user_id=row["buyer_user_id"],
            buyer_email=row["buyer_email"],
            code=row["code"],
            status=row["status"],
            price_paid_cents=row["price_paid_cents"],
            checked_in_at=row["checked_in_at"],
            created_at=row["created_at"],
        )

    @staticmethod
    def to_row(ticket: Ticket) -> dict[str, object]:
        return {
            "id": ticket.id.value,
            "event_id": ticket.event_id.value,
            "buyer_user_id": None if ticket.buyer_user_id is None else ticket.buyer_user_id.value,
            "buyer_email": ticket.buyer_email.value,
            "code": ticket.code.value,
            "status": ticket.status.value,
            "price_paid_cents": ticket.price_paid.cents,
            "checked_in_at": ticket.checked_in_at,
            "created_at": ticket.created_at,
        }
