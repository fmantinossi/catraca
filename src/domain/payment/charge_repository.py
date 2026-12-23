from datetime import datetime
from typing import Protocol

from domain.payment.charge_entity import Charge
from domain.payment.charge_id_vo import ChargeId


class ChargeRepository(Protocol):
    def find_by_id(self, charge_id: ChargeId) -> Charge | None: ...

    def list_due_ids(self, now: datetime) -> list[ChargeId]:
        """Cobrancas vencidas e ainda nao aplicadas, da mais antiga para a mais nova."""
        ...

    def save(self, charge: Charge) -> None:
        """Upsert por id."""
        ...

    def delete(self, charge_id: ChargeId) -> None: ...
