"""Executa as migrations no banco de DATABASE_URL.

Suba sempre com `heads`, no plural: features paralelas podem criar mais de uma ponta.
"""

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from config.env import load_config

engine = create_engine(load_config().database_url, poolclass=NullPool)
with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
