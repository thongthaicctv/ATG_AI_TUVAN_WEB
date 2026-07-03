"""add review articles and ai tasks

Revision ID: 202607040001
Revises: 202607030002
Create Date: 2026-07-04 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = "202607040001"
down_revision = "202607030002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "review_articles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("content", mysql.LONGTEXT(), nullable=True),
        sa.Column("seo_title", sa.String(length=255), nullable=True),
        sa.Column("seo_description", sa.Text(), nullable=True),
        sa.Column("keywords", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="pending_review"),
        sa.Column("ai_generated", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("published_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug", name="uq_review_articles_slug"),
    )
    op.create_index("ix_review_articles_id", "review_articles", ["id"], unique=False)
    op.create_index("ix_review_articles_product_id", "review_articles", ["product_id"], unique=False)
    op.create_index("ix_review_articles_slug", "review_articles", ["slug"], unique=False)
    op.create_index("ix_review_articles_status", "review_articles", ["status"], unique=False)
    op.create_index("ix_review_articles_ai_generated", "review_articles", ["ai_generated"], unique=False)
    op.create_index("ix_review_articles_published_at", "review_articles", ["published_at"], unique=False)
    op.create_index("ix_review_articles_created_at", "review_articles", ["created_at"], unique=False)

    op.create_table(
        "ai_tasks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("task_type", sa.String(length=100), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=True),
        sa.Column("article_id", sa.Integer(), nullable=True),
        sa.Column("input_data", mysql.LONGTEXT(), nullable=True),
        sa.Column("output_data", mysql.LONGTEXT(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["article_id"], ["review_articles.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_tasks_id", "ai_tasks", ["id"], unique=False)
    op.create_index("ix_ai_tasks_task_type", "ai_tasks", ["task_type"], unique=False)
    op.create_index("ix_ai_tasks_product_id", "ai_tasks", ["product_id"], unique=False)
    op.create_index("ix_ai_tasks_article_id", "ai_tasks", ["article_id"], unique=False)
    op.create_index("ix_ai_tasks_status", "ai_tasks", ["status"], unique=False)
    op.create_index("ix_ai_tasks_created_at", "ai_tasks", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_ai_tasks_created_at", table_name="ai_tasks")
    op.drop_index("ix_ai_tasks_status", table_name="ai_tasks")
    op.drop_index("ix_ai_tasks_article_id", table_name="ai_tasks")
    op.drop_index("ix_ai_tasks_product_id", table_name="ai_tasks")
    op.drop_index("ix_ai_tasks_task_type", table_name="ai_tasks")
    op.drop_index("ix_ai_tasks_id", table_name="ai_tasks")
    op.drop_table("ai_tasks")

    op.drop_index("ix_review_articles_created_at", table_name="review_articles")
    op.drop_index("ix_review_articles_published_at", table_name="review_articles")
    op.drop_index("ix_review_articles_ai_generated", table_name="review_articles")
    op.drop_index("ix_review_articles_status", table_name="review_articles")
    op.drop_index("ix_review_articles_slug", table_name="review_articles")
    op.drop_index("ix_review_articles_product_id", table_name="review_articles")
    op.drop_index("ix_review_articles_id", table_name="review_articles")
    op.drop_table("review_articles")
