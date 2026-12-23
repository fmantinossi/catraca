"""Ingressos e cobrancas. O schema e criado em migrations/versions/f03_tickets.py."""

from sqlalchemy import Column, DateTime, Integer, MetaData, Table, Text, case, func, select

from domain.event.event_status_vo import EventStatus
from domain.ticket.ticket_status_vo import OCCUPYING_STATUSES
from infra.persistence.event_tables import events

_metadata = MetaData()

tickets = Table(
    "tickets",
    _metadata,
    Column("id", Text, primary_key=True),
    Column("event_id", Text, nullable=False),
    Column("buyer_user_id", Text),
    Column("buyer_email", Text, nullable=False),
    Column("code", Text, nullable=False),
    Column("status", Text, nullable=False),
    Column("price_paid_cents", Integer, nullable=False),
    Column("checked_in_at", DateTime(timezone=True)),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

charges = Table(
    "charges",
    _metadata,
    Column("id", Text, primary_key=True),
    Column("ticket_id", Text, nullable=False),
    Column("outcome", Text, nullable=False),
    Column("due_at", DateTime(timezone=True), nullable=False),
    Column("settled_at", DateTime(timezone=True)),
)

# R05 em SQL: o ingresso ocupa vaga.
occupies_seat = tickets.c.status.in_(sorted(status.value for status in OCCUPYING_STATUSES))

_occupied = (
    select(func.count())
    .select_from(tickets)
    .where(tickets.c.event_id == events.c.id, occupies_seat)
    .correlate(events)
    .scalar_subquery()
)
# R05 em SQL: vagas disponiveis de cada linha de `events`, no mesmo comando que a le.
available_seats = case(
    (events.c.status == EventStatus.CANCELLED.value, 0), else_=events.c.capacity - _occupied
).label("available_seats")
