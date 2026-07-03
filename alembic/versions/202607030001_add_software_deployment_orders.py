"""add software deployment orders

Revision ID: 202607030001
Revises: 202607020002
Create Date: 2026-07-03 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "202607030001"
down_revision = "202607020002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "software_deployment_orders",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lead_id", sa.Integer(), nullable=False),
        sa.Column("quote_id", sa.Integer(), nullable=False),
        sa.Column("customer_name", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=50), nullable=False),
        sa.Column("company_name", sa.String(length=255), nullable=True),
        sa.Column("package_id", sa.Integer(), nullable=True),
        sa.Column("machine_id", sa.String(length=255), nullable=True),
        sa.Column("license_key", sa.Text(), nullable=True),
        sa.Column("max_camera", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_scanner", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("license_days", sa.Integer(), nullable=False, server_default="365"),
        sa.Column("expire_date", sa.Date(), nullable=True),
        sa.Column("deployment_status", sa.String(length=50), nullable=False, server_default="waiting_payment"),
        sa.Column("payment_status", sa.String(length=50), nullable=False, server_default="unpaid"),
        sa.Column("assigned_user_id", sa.Integer(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["assigned_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["lead_id"], ["software_leads.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["package_id"], ["software_packages.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["quote_id"], ["software_quotes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("quote_id", name="uq_software_deployment_orders_quote_id"),
    )
    op.create_index("ix_software_deployment_orders_id", "software_deployment_orders", ["id"], unique=False)
    op.create_index("ix_software_deployment_orders_lead_id", "software_deployment_orders", ["lead_id"], unique=False)
    op.create_index("ix_software_deployment_orders_package_id", "software_deployment_orders", ["package_id"], unique=False)
    op.create_index(
        "ix_software_deployment_orders_assigned_user_id",
        "software_deployment_orders",
        ["assigned_user_id"],
        unique=False,
    )
    op.create_index(
        "ix_software_deployment_orders_payment_status",
        "software_deployment_orders",
        ["payment_status"],
        unique=False,
    )
    op.create_index(
        "ix_software_deployment_orders_deployment_status",
        "software_deployment_orders",
        ["deployment_status"],
        unique=False,
    )
    op.create_index(
        "ix_software_deployment_orders_expire_date",
        "software_deployment_orders",
        ["expire_date"],
        unique=False,
    )
    op.create_index(
        "ix_software_deployment_orders_created_at",
        "software_deployment_orders",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_software_deployment_orders_created_at", table_name="software_deployment_orders")
    op.drop_index("ix_software_deployment_orders_expire_date", table_name="software_deployment_orders")
    op.drop_index("ix_software_deployment_orders_deployment_status", table_name="software_deployment_orders")
    op.drop_index("ix_software_deployment_orders_payment_status", table_name="software_deployment_orders")
    op.drop_index("ix_software_deployment_orders_assigned_user_id", table_name="software_deployment_orders")
    op.drop_index("ix_software_deployment_orders_package_id", table_name="software_deployment_orders")
    op.drop_index("ix_software_deployment_orders_lead_id", table_name="software_deployment_orders")
    op.drop_index("ix_software_deployment_orders_id", table_name="software_deployment_orders")
    op.drop_table("software_deployment_orders")
