from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.user import utc_now


class ConsultationOrder(Base):
    __tablename__ = "consultation_orders"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    order_code = Column(String(50), unique=True, nullable=False, index=True)
    customer_name = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=False)
    zalo = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    province = Column(String(100), nullable=True)
    topic = Column(String(255), nullable=True)
    content = Column(Text, nullable=True)
    ai_summary = Column(Text, nullable=True)
    ai_answer = Column(Text, nullable=True)
    priority = Column(String(50), nullable=False, default="normal")
    source = Column(String(100), nullable=False, default="web_form")
    status = Column(String(50), nullable=False, default="new")
    assigned_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    assigned_user = relationship("User", foreign_keys=[assigned_user_id])
    notes = relationship(
        "OrderNote",
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="desc(OrderNote.created_at)",
    )
    status_logs = relationship(
        "OrderStatusLog",
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="desc(OrderStatusLog.created_at)",
    )


class OrderNote(Base):
    __tablename__ = "order_notes"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    order_id = Column(Integer, ForeignKey("consultation_orders.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    note = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=utc_now)

    order = relationship("ConsultationOrder", back_populates="notes")
    user = relationship("User", foreign_keys=[user_id])


class OrderStatusLog(Base):
    __tablename__ = "order_status_logs"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    order_id = Column(Integer, ForeignKey("consultation_orders.id"), nullable=False)
    old_status = Column(String(50), nullable=True)
    new_status = Column(String(50), nullable=True)
    changed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)

    order = relationship("ConsultationOrder", back_populates="status_logs")
    changed_by_user = relationship("User", foreign_keys=[changed_by])

