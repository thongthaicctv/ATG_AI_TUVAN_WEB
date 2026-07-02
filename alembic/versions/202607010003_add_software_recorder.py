"""add software recorder module

Revision ID: 202607010003
Revises: 202607010002
Create Date: 2026-07-01 00:00:03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "202607010003"
down_revision: Union[str, None] = "202607010002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "software_products",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="active"),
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
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_software_products_code"),
    )
    op.create_index("ix_software_products_code", "software_products", ["code"], unique=False)
    op.create_index("ix_software_products_id", "software_products", ["id"], unique=False)
    op.create_index("ix_software_products_status", "software_products", ["status"], unique=False)

    op.create_table(
        "software_packages",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("package_name", sa.String(length=255), nullable=False),
        sa.Column("package_code", sa.String(length=100), nullable=False),
        sa.Column("max_camera", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_scanner", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("license_days", sa.Integer(), nullable=False, server_default="365"),
        sa.Column("base_price", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("setup_fee", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("maintenance_fee", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="active"),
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
        sa.ForeignKeyConstraint(["product_id"], ["software_products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id", "package_code", name="uq_software_packages_product_code"),
    )
    op.create_index("ix_software_packages_id", "software_packages", ["id"], unique=False)
    op.create_index("ix_software_packages_package_code", "software_packages", ["package_code"], unique=False)
    op.create_index("ix_software_packages_status", "software_packages", ["status"], unique=False)

    op.create_table(
        "software_leads",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("consultation_order_id", sa.Integer(), nullable=True),
        sa.Column("customer_name", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=50), nullable=False),
        sa.Column("zalo", sa.String(length=50), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("company_name", sa.String(length=255), nullable=True),
        sa.Column("province", sa.String(length=100), nullable=True),
        sa.Column("business_type", sa.String(length=255), nullable=True),
        sa.Column("camera_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("scanner_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("orders_per_day", sa.Integer(), nullable=True),
        sa.Column("storage_days", sa.Integer(), nullable=True),
        sa.Column("camera_brand", sa.String(length=255), nullable=True),
        sa.Column("need_web_index", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("need_excel_report", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("need_remote_access", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("need_mariadb", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("need_multi_user", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("current_problem", sa.Text(), nullable=True),
        sa.Column("suggested_package_id", sa.Integer(), nullable=True),
        sa.Column("ai_analysis", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="new"),
        sa.Column("assigned_user_id", sa.Integer(), nullable=True),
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
        sa.ForeignKeyConstraint(["assigned_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["consultation_order_id"], ["consultation_orders.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["suggested_package_id"], ["software_packages.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("consultation_order_id", name="uq_software_leads_consultation_order_id"),
    )
    op.create_index("ix_software_leads_created_at", "software_leads", ["created_at"], unique=False)
    op.create_index("ix_software_leads_id", "software_leads", ["id"], unique=False)
    op.create_index("ix_software_leads_status", "software_leads", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_software_leads_status", table_name="software_leads")
    op.drop_index("ix_software_leads_id", table_name="software_leads")
    op.drop_index("ix_software_leads_created_at", table_name="software_leads")
    op.drop_table("software_leads")

    op.drop_index("ix_software_packages_status", table_name="software_packages")
    op.drop_index("ix_software_packages_package_code", table_name="software_packages")
    op.drop_index("ix_software_packages_id", table_name="software_packages")
    op.drop_table("software_packages")

    op.drop_index("ix_software_products_status", table_name="software_products")
    op.drop_index("ix_software_products_id", table_name="software_products")
    op.drop_index("ix_software_products_code", table_name="software_products")
    op.drop_table("software_products")
