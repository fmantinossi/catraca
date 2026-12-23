"""Tabela de eventos. O schema e criado em migrations/versions/f02_events.py."""

from sqlalchemy import Column, DateTime, Integer, MetaData, Table, Text

_metadata = MetaData()

events = Table(
    "events",
    _metadata,
    Column("id", Text, primary_key=True),
    Column("organizer_id", Text, nullable=False),
    Column("name", Text, nullable=False),
    Column("starts_at", DateTime(timezone=True), nullable=False),
    Column("venue", Text, nullable=False),
    Column("capacity", Integer, nullable=False),
    Column("price_cents", Integer, nullable=False),
    Column("status", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)
