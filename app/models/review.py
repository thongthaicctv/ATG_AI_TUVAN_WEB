from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.user import utc_now


class ReviewArticle(Base):
    __tablename__ = "review_articles"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, nullable=False, index=True)
    summary = Column(Text, nullable=True)
    content = Column(LONGTEXT, nullable=True)
    seo_title = Column(String(255), nullable=True)
    seo_description = Column(Text, nullable=True)
    keywords = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="pending_review", index=True)
    ai_generated = Column(Boolean, nullable=False, default=True, index=True)
    published_at = Column(DateTime, nullable=True, index=True)
    created_at = Column(DateTime, nullable=False, default=utc_now, index=True)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    product = relationship("Product", back_populates="review_articles")
    ai_tasks = relationship("AITask", back_populates="article")

    @property
    def created_by_openclaw(self) -> bool:
        return any(task.task_type == "openclaw_create_review" for task in self.ai_tasks)


class AITask(Base):
    __tablename__ = "ai_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    task_type = Column(String(100), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True, index=True)
    article_id = Column(Integer, ForeignKey("review_articles.id"), nullable=True, index=True)
    input_data = Column(LONGTEXT, nullable=True)
    output_data = Column(LONGTEXT, nullable=True)
    status = Column(String(50), nullable=False, default="pending", index=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now, index=True)
    completed_at = Column(DateTime, nullable=True)

    product = relationship("Product", back_populates="ai_tasks")
    article = relationship("ReviewArticle", back_populates="ai_tasks")
