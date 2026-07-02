"""add public quote token

Revision ID: 202607020002
Revises: 202607020001
Create Date: 2026-07-02 15:56:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "202607020002"
down_revision: Union[str, None] = "202607020001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("software_quotes", sa.Column("public_token", sa.String(length=255), nullable=True))
    op.add_column("software_quotes", sa.Column("public_token_created_at", sa.DateTime(), nullable=True))
    op.add_column("software_quotes", sa.Column("customer_accepted_at", sa.DateTime(), nullable=True))
    op.add_column("software_quotes", sa.Column("customer_accept_ip", sa.String(length=100), nullable=True))
    op.add_column("software_quotes", sa.Column("customer_accept_user_agent", sa.Text(), nullable=True))
    op.create_index("ix_software_quotes_public_token", "software_quotes", ["public_token"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_software_quotes_public_token", table_name="software_quotes")
    op.drop_column("software_quotes", "customer_accept_user_agent")
    op.drop_column("software_quotes", "customer_accept_ip")
    op.drop_column("software_quotes", "customer_accepted_at")
    op.drop_column("software_quotes", "public_token_created_at")
    op.drop_column("software_quotes", "public_token")
