from datetime import datetime

from domain.payment.charge_entity import Charge
from domain.payment.charge_id_vo import ChargeId


class ChargeInMemoryRepository:
    def __init__(self) -> None:
        self.charges: dict[ChargeId, Charge] = {}

    def find_by_id(self, charge_id: ChargeId) -> Charge | None:
        return self.charges.get(charge_id)

    def list_due_ids(self, now: datetime) -> list[ChargeId]:
        due = (c for c in self.charges.values() if c.settled_at is None and c.due_at <= now)
        return [charge.id for charge in sorted(due, key=lambda charge: charge.due_at)]

    def save(self, charge: Charge) -> None:
        self.charges[charge.id] = charge

    def delete(self, charge_id: ChargeId) -> None:
        self.charges.pop(charge_id, None)
