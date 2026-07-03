from sqlalchemy import Column, DateTime, Integer, Numeric, String, Text
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.user import utc_now


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    name = Column(String(255), nullable=False)
    brand = Column(String(100), nullable=True, index=True)
    category = Column(String(100), nullable=True, index=True)
    model = Column(String(100), nullable=True, index=True)
    short_description = Column(Text, nullable=True)
    specs = Column(LONGTEXT, nullable=True)
    price = Column(Numeric(15, 2), nullable=False, default=0)
    image_url = Column(Text, nullable=True)
    source_url = Column(Text, nullable=True)
    advantages = Column(LONGTEXT, nullable=True)
    disadvantages = Column(LONGTEXT, nullable=True)
    target_user = Column(LONGTEXT, nullable=True)
    status = Column(String(50), nullable=False, default="active", index=True)
    created_at = Column(DateTime, nullable=False, default=utc_now, index=True)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    review_articles = relationship(
        "ReviewArticle",
        back_populates="product",
        order_by="desc(ReviewArticle.created_at)",
    )
    ai_tasks = relationship(
        "AITask",
        back_populates="product",
        order_by="desc(AITask.created_at)",
    )
