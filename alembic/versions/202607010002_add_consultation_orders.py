"""add consultation orders

Revision ID: 202607010002
Revises: 202607010001
Create Date: 2026-07-01 00:00:02
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "202607010002"
down_revision: Union[str, None] = "202607010001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "consultation_orders",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("order_code", sa.String(length=50), nullable=False),
        sa.Column("customer_name", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=50), nullable=False),
        sa.Column("zalo", sa.String(length=50), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("province", sa.String(length=100), nullable=True),
        sa.Column("topic", sa.String(length=255), nullable=True),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("ai_summary", sa.Text(), nullable=True),
        sa.Column("ai_answer", sa.Text(), nullable=True),
        sa.Column("priority", sa.String(length=50), nullable=False, server_default="normal"),
        sa.Column("source", sa.String(length=100), nullable=False, server_default="web_form"),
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
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_code", name="uq_consultation_orders_order_code"),
    )
    op.create_index("ix_consultation_orders_created_at", "consultation_orders", ["created_at"], unique=False)
    op.create_index("ix_consultation_orders_id", "consultation_orders", ["id"], unique=False)
    op.create_index("ix_consultation_orders_order_code", "consultation_orders", ["order_code"], unique=False)
    op.create_index("ix_consultation_orders_priority", "consultation_orders", ["priority"], unique=False)
    op.create_index("ix_consultation_orders_status", "consultation_orders", ["status"], unique=False)

    op.create_table(
        "order_notes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(["order_id"], ["consultation_orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_order_notes_id", "order_notes", ["id"], unique=False)
    op.create_index("ix_order_notes_order_id", "order_notes", ["order_id"], unique=False)

    op.create_table(
        "order_status_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("old_status", sa.String(length=50), nullable=True),
        sa.Column("new_status", sa.String(length=50), nullable=True),
        sa.Column("changed_by", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(["changed_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["order_id"], ["consultation_orders.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_order_status_logs_id", "order_status_logs", ["id"], unique=False)
    op.create_index("ix_order_status_logs_order_id", "order_status_logs", ["order_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_order_status_logs_order_id", table_name="order_status_logs")
    op.drop_index("ix_order_status_logs_id", table_name="order_status_logs")
    op.drop_table("order_status_logs")

    op.drop_index("ix_order_notes_order_id", table_name="order_notes")
    op.drop_index("ix_order_notes_id", table_name="order_notes")
    op.drop_table("order_notes")

    op.drop_index("ix_consultation_orders_status", table_name="consultation_orders")
    op.drop_index("ix_consultation_orders_priority", table_name="consultation_orders")
    op.drop_index("ix_consultation_orders_order_code", table_name="consultation_orders")
    op.drop_index("ix_consultation_orders_id", table_name="consultation_orders")
    op.drop_index("ix_consultation_orders_created_at", table_name="consultation_orders")
    op.drop_table("consultation_orders")

