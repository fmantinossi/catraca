"""Ingressos e cobrancas.

Ja traz tudo o que check-in, cancelamento, API e painel gravam ou leem: essas features nao
criam migrations.
"""

import sqlalchemy as sa
from alembic import op

revision = "f03_tickets"
down_revision = "f02_events"


def upgrade() -> None:
    op.create_table(
        "tickets",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("event_id", sa.Text, sa.ForeignKey("events.id"), nullable=False),
        # Nulo na venda por parceiro, que so informa o e-mail.
        sa.Column("buyer_user_id", sa.Text, sa.ForeignKey("users.id")),
        sa.Column("buyer_email", sa.Text, nullable=False),
        sa.Column("code", sa.Text, nullable=False),
        sa.Column("status", sa.Text, nullable=False),
        sa.Column("price_paid_cents", sa.Integer, nullable=False),
        sa.Column("checked_in_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("code", name="uq_tickets_code"),
        sa.CheckConstraint("price_paid_cents > 0", name="ck_tickets_price_paid"),
        sa.CheckConstraint(
            "status IN ('pending', 'confirmed', 'declined', 'cancelled', 'refunded')",
            name="ck_tickets_status",
        ),
        sa.CheckConstraint(
            "checked_in_at IS NULL OR status IN ('confirmed', 'refunded')",
            name="ck_tickets_checked_in",
        ),
    )
    op.create_index("ix_tickets_event_id_status", "tickets", ["event_id", "status"])
    op.create_index("ix_tickets_buyer_user_id", "tickets", ["buyer_user_id", "created_at"])
    op.create_table(
        "charges",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column(
            "ticket_id", sa.Text, sa.ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("outcome", sa.Text, nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("settled_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("ticket_id", name="uq_charges_ticket_id"),
        sa.CheckConstraint("outcome IN ('approved', 'declined')", name="ck_charges_outcome"),
    )
    op.create_index(
        "ix_charges_due_at", "charges", ["due_at"], postgresql_where=sa.text("settled_at IS NULL")
    )


def downgrade() -> None:
    op.drop_table("charges")
    op.drop_table("tickets")
