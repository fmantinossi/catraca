from datetime import datetime

from sqlalchemy import Engine, delete, select
from sqlalchemy.dialects.postgresql import insert

from domain.payment.charge_entity import Charge
from domain.payment.charge_id_vo import ChargeId
from infra.persistence.ticket_tables import charges
from infra.persistence.transaction_context import current_connection
from infra.repository.payment.charge_mapper import ChargeMapper


class ChargeSqlAlchemyRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def find_by_id(self, charge_id: ChargeId) -> Charge | None:
        statement = select(charges).where(charges.c.id == charge_id.value)
        with current_connection(self._engine) as connection:
            row = connection.execute(statement).mappings().one_or_none()
        return None if row is None else ChargeMapper.to_domain(row)

    def list_due_ids(self, now: datetime) -> list[ChargeId]:
        statement = (
            select(charges.c.id)
            .where(charges.c.settled_at.is_(None), charges.c.due_at <= now)
            .order_by(charges.c.due_at)
        )
        with current_connection(self._engine) as connection:
            return [ChargeId.create(value) for value in connection.execute(statement).scalars()]

    def save(self, charge: Charge) -> None:
        row = ChargeMapper.to_row(charge)
        statement = (
            insert(charges).values(row).on_conflict_do_update(index_elements=["id"], set_=row)
        )
        with current_connection(self._engine) as connection:
            connection.execute(statement)

    def delete(self, charge_id: ChargeId) -> None:
        with current_connection(self._engine) as connection:
            connection.execute(delete(charges).where(charges.c.id == charge_id.value))
