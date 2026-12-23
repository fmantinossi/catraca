"""Tabelas de contas. O schema e criado em migrations/versions/f01_users_sessions.py."""

from sqlalchemy import Column, DateTime, MetaData, Table, Text

_metadata = MetaData()

users = Table(
    "users",
    _metadata,
    Column("id", Text, primary_key=True),
    Column("name", Text, nullable=False),
    Column("email", Text, nullable=False),
    Column("password_hash", Text, nullable=False),
    Column("role", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

sessions = Table(
    "sessions",
    _metadata,
    Column("token_hash", Text, primary_key=True),
    Column("user_id", Text, nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
)
