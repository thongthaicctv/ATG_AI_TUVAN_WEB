"""add software quotes

Revision ID: 202607020001
Revises: 202607010003
Create Date: 2026-07-02 12:00:01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "202607020001"
down_revision: Union[str, None] = "202607010003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "software_quotes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lead_id", sa.Integer(), nullable=False),
        sa.Column("quote_code", sa.String(length=50), nullable=False),
        sa.Column("customer_name", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=50), nullable=False),
        sa.Column("company_name", sa.String(length=255), nullable=True),
        sa.Column("package_id", sa.Integer(), nullable=True),
        sa.Column("max_camera", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_scanner", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("license_days", sa.Integer(), nullable=False, server_default="365"),
        sa.Column("software_price", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("setup_fee", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("customization_fee", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("maintenance_fee", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("discount", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("total_amount", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="draft"),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["lead_id"], ["software_leads.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["package_id"], ["software_packages.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("quote_code", name="uq_software_quotes_quote_code"),
    )
    op.create_index("ix_software_quotes_id", "software_quotes", ["id"], unique=False)
    op.create_index("ix_software_quotes_lead_id", "software_quotes", ["lead_id"], unique=False)
    op.create_index("ix_software_quotes_quote_code", "software_quotes", ["quote_code"], unique=False)
    op.create_index("ix_software_quotes_status", "software_quotes", ["status"], unique=False)
    op.create_index("ix_software_quotes_created_at", "software_quotes", ["created_at"], unique=False)

    op.create_table(
        "software_quote_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("quote_id", sa.Integer(), nullable=False),
        sa.Column("item_name", sa.String(length=255), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("unit_price", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("total_price", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(["quote_id"], ["software_quotes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_software_quote_items_id", "software_quote_items", ["id"], unique=False)
    op.create_index("ix_software_quote_items_quote_id", "software_quote_items", ["quote_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_software_quote_items_quote_id", table_name="software_quote_items")
    op.drop_index("ix_software_quote_items_id", table_name="software_quote_items")
    op.drop_table("software_quote_items")

    op.drop_index("ix_software_quotes_created_at", table_name="software_quotes")
    op.drop_index("ix_software_quotes_status", table_name="software_quotes")
    op.drop_index("ix_software_quotes_quote_code", table_name="software_quotes")
    op.drop_index("ix_software_quotes_lead_id", table_name="software_quotes")
    op.drop_index("ix_software_quotes_id", table_name="software_quotes")
    op.drop_table("software_quotes")
