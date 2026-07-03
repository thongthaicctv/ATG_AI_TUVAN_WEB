from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.user import utc_now


class SoftwareProduct(Base):
    __tablename__ = "software_products"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    name = Column(String(255), nullable=False)
    code = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="active", index=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    packages = relationship(
        "SoftwarePackage",
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="SoftwarePackage.id.asc()",
    )


class SoftwarePackage(Base):
    __tablename__ = "software_packages"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    product_id = Column(Integer, ForeignKey("software_products.id"), nullable=False)
    package_name = Column(String(255), nullable=False)
    package_code = Column(String(100), nullable=False, index=True)
    max_camera = Column(Integer, nullable=False, default=0)
    max_scanner = Column(Integer, nullable=False, default=0)
    license_days = Column(Integer, nullable=False, default=365)
    base_price = Column(Numeric(15, 2), nullable=False, default=0)
    setup_fee = Column(Numeric(15, 2), nullable=False, default=0)
    maintenance_fee = Column(Numeric(15, 2), nullable=False, default=0)
    description = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="active", index=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    product = relationship("SoftwareProduct", back_populates="packages")
    leads = relationship("SoftwareLead", back_populates="suggested_package")
    quotes = relationship("SoftwareQuote", back_populates="package")
    deployments = relationship("SoftwareDeploymentOrder", back_populates="package")


class SoftwareLead(Base):
    __tablename__ = "software_leads"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    consultation_order_id = Column(
        Integer,
        ForeignKey("consultation_orders.id"),
        nullable=True,
        unique=True,
    )
    customer_name = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=False)
    zalo = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    company_name = Column(String(255), nullable=True)
    province = Column(String(100), nullable=True)
    business_type = Column(String(255), nullable=True)
    camera_count = Column(Integer, nullable=False, default=0)
    scanner_count = Column(Integer, nullable=False, default=0)
    orders_per_day = Column(Integer, nullable=True)
    storage_days = Column(Integer, nullable=True)
    camera_brand = Column(String(255), nullable=True)
    need_web_index = Column(Boolean, nullable=False, default=False)
    need_excel_report = Column(Boolean, nullable=False, default=False)
    need_remote_access = Column(Boolean, nullable=False, default=False)
    need_mariadb = Column(Boolean, nullable=False, default=False)
    need_multi_user = Column(Boolean, nullable=False, default=False)
    current_problem = Column(Text, nullable=True)
    suggested_package_id = Column(Integer, ForeignKey("software_packages.id"), nullable=True)
    ai_analysis = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="new", index=True)
    assigned_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    consultation_order = relationship("ConsultationOrder")
    suggested_package = relationship("SoftwarePackage", back_populates="leads")
    assigned_user = relationship("User", foreign_keys=[assigned_user_id])
    quotes = relationship(
        "SoftwareQuote",
        back_populates="lead",
        cascade="all, delete-orphan",
        order_by="desc(SoftwareQuote.created_at)",
    )
    deployments = relationship(
        "SoftwareDeploymentOrder",
        back_populates="lead",
        cascade="all, delete-orphan",
        order_by="desc(SoftwareDeploymentOrder.created_at)",
    )


class SoftwareQuote(Base):
    __tablename__ = "software_quotes"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    lead_id = Column(Integer, ForeignKey("software_leads.id"), nullable=False, index=True)
    quote_code = Column(String(50), unique=True, nullable=False, index=True)
    customer_name = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=False)
    company_name = Column(String(255), nullable=True)
    package_id = Column(Integer, ForeignKey("software_packages.id"), nullable=True)
    max_camera = Column(Integer, nullable=False, default=0)
    max_scanner = Column(Integer, nullable=False, default=0)
    license_days = Column(Integer, nullable=False, default=365)
    software_price = Column(Numeric(15, 2), nullable=False, default=0)
    setup_fee = Column(Numeric(15, 2), nullable=False, default=0)
    customization_fee = Column(Numeric(15, 2), nullable=False, default=0)
    maintenance_fee = Column(Numeric(15, 2), nullable=False, default=0)
    discount = Column(Numeric(15, 2), nullable=False, default=0)
    total_amount = Column(Numeric(15, 2), nullable=False, default=0)
    note = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="draft", index=True)
    public_token = Column(String(255), nullable=True, index=True)
    public_token_created_at = Column(DateTime, nullable=True)
    customer_accepted_at = Column(DateTime, nullable=True)
    customer_accept_ip = Column(String(100), nullable=True)
    customer_accept_user_agent = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    lead = relationship("SoftwareLead", back_populates="quotes")
    package = relationship("SoftwarePackage", back_populates="quotes")
    creator = relationship("User", foreign_keys=[created_by])
    items = relationship(
        "SoftwareQuoteItem",
        back_populates="quote",
        cascade="all, delete-orphan",
        order_by="SoftwareQuoteItem.id.asc()",
    )
    deployment_order = relationship(
        "SoftwareDeploymentOrder",
        back_populates="quote",
        cascade="all, delete-orphan",
        uselist=False,
    )


class SoftwareQuoteItem(Base):
    __tablename__ = "software_quote_items"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    quote_id = Column(Integer, ForeignKey("software_quotes.id"), nullable=False, index=True)
    item_name = Column(String(255), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    unit_price = Column(Numeric(15, 2), nullable=False, default=0)
    total_price = Column(Numeric(15, 2), nullable=False, default=0)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    quote = relationship("SoftwareQuote", back_populates="items")


class SoftwareDeploymentOrder(Base):
    __tablename__ = "software_deployment_orders"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    lead_id = Column(Integer, ForeignKey("software_leads.id"), nullable=False, index=True)
    quote_id = Column(Integer, ForeignKey("software_quotes.id"), nullable=False, unique=True)
    customer_name = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=False)
    company_name = Column(String(255), nullable=True)
    package_id = Column(Integer, ForeignKey("software_packages.id"), nullable=True, index=True)
    machine_id = Column(String(255), nullable=True)
    license_key = Column(Text, nullable=True)
    max_camera = Column(Integer, nullable=False, default=0)
    max_scanner = Column(Integer, nullable=False, default=0)
    license_days = Column(Integer, nullable=False, default=365)
    expire_date = Column(Date, nullable=True, index=True)
    deployment_status = Column(String(50), nullable=False, default="waiting_payment", index=True)
    payment_status = Column(String(50), nullable=False, default="unpaid", index=True)
    assigned_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    lead = relationship("SoftwareLead", back_populates="deployments")
    quote = relationship("SoftwareQuote", back_populates="deployment_order")
    package = relationship("SoftwarePackage", back_populates="deployments")
    assigned_user = relationship("User", foreign_keys=[assigned_user_id])
