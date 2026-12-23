from sqlalchemy import RowMapping

from domain.payment.charge_entity import Charge


class ChargeMapper:
    @staticmethod
    def to_domain(row: RowMapping) -> Charge:
        return Charge.restore(
            charge_id=row["id"],
            ticket_id=row["ticket_id"],
            outcome=row["outcome"],
            due_at=row["due_at"],
            settled_at=row["settled_at"],
        )

    @staticmethod
    def to_row(charge: Charge) -> dict[str, object]:
        return {
            "id": charge.id.value,
            "ticket_id": charge.ticket_id.value,
            "outcome": charge.outcome.value,
            "due_at": charge.due_at,
            "settled_at": charge.settled_at,
        }
