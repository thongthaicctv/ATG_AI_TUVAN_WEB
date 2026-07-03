from datetime import date, timedelta

from sqlalchemy import and_, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.consultation import OrderStatusLog
from app.models.software import SoftwareDeploymentOrder, SoftwareLead, SoftwareQuote
from app.models.user import User
from app.services.software_consulting_service import (
    LEAD_STATUS_LABELS,
    can_view_all_software_leads,
    normalize_optional_text,
)
from app.services.software_quote_service import ORDER_STATUS_KEEP_WHEN_ACCEPTED


DEPLOYMENT_STATUS_OPTIONS = [
    ("waiting_payment", "Chờ thanh toán", "warning"),
    ("waiting_machine_id", "Chờ machine ID", "secondary"),
    ("waiting_install", "Chờ cài đặt", "info"),
    ("installing", "Đang cài đặt", "primary"),
    ("deployed", "Đã triển khai", "success"),
    ("supporting", "Đang hỗ trợ", "dark"),
    ("cancelled", "Hủy", "danger"),
]

PAYMENT_STATUS_OPTIONS = [
    ("unpaid", "Chưa thanh toán", "secondary"),
    ("deposit_paid", "Đã đặt cọc", "info"),
    ("paid", "Đã thanh toán", "success"),
    ("refunded", "Đã hoàn tiền", "warning"),
]

DEPLOYMENT_STATUS_LABELS = {value: label for value, label, _ in DEPLOYMENT_STATUS_OPTIONS}
DEPLOYMENT_STATUS_BADGES = {value: badge for value, _, badge in DEPLOYMENT_STATUS_OPTIONS}
PAYMENT_STATUS_LABELS = {value: label for value, label, _ in PAYMENT_STATUS_OPTIONS}
PAYMENT_STATUS_BADGES = {value: badge for value, _, badge in PAYMENT_STATUS_OPTIONS}


def can_manage_software_deployments(user: User) -> bool:
    return user.role in {"root", "admin"}


def apply_deployment_scope(query, user: User):
    if can_view_all_software_leads(user):
        return query
    return query.filter(SoftwareDeploymentOrder.assigned_user_id == user.id)


def list_software_deployments(
    db: Session,
    user: User,
    *,
    keyword: str | None = None,
    payment_status: str | None = None,
    deployment_status: str | None = None,
    package_id: str | None = None,
    assigned_user_id: str | None = None,
) -> list[SoftwareDeploymentOrder]:
    query = apply_deployment_scope(db.query(SoftwareDeploymentOrder), user)

    clean_keyword = (keyword or "").strip()
    if clean_keyword:
        like_value = f"%{clean_keyword}%"
        query = query.filter(
            or_(
                SoftwareDeploymentOrder.customer_name.like(like_value),
                SoftwareDeploymentOrder.phone.like(like_value),
                SoftwareDeploymentOrder.company_name.like(like_value),
                SoftwareDeploymentOrder.machine_id.like(like_value),
            )
        )

    if payment_status in PAYMENT_STATUS_LABELS:
        query = query.filter(SoftwareDeploymentOrder.payment_status == payment_status)

    if deployment_status in DEPLOYMENT_STATUS_LABELS:
        query = query.filter(SoftwareDeploymentOrder.deployment_status == deployment_status)

    clean_package_id = (package_id or "").strip()
    if clean_package_id.isdigit():
        query = query.filter(SoftwareDeploymentOrder.package_id == int(clean_package_id))

    clean_assigned_user_id = (assigned_user_id or "").strip()
    if can_view_all_software_leads(user) and clean_assigned_user_id.isdigit():
        query = query.filter(SoftwareDeploymentOrder.assigned_user_id == int(clean_assigned_user_id))

    return query.order_by(SoftwareDeploymentOrder.created_at.desc()).limit(200).all()


def get_deployment_for_user(
    db: Session,
    deployment_id: int,
    user: User,
) -> SoftwareDeploymentOrder | None:
    query = apply_deployment_scope(db.query(SoftwareDeploymentOrder), user)
    return query.filter(SoftwareDeploymentOrder.id == deployment_id).first()


def get_deployment_for_quote(db: Session, quote_id: int) -> SoftwareDeploymentOrder | None:
    return (
        db.query(SoftwareDeploymentOrder)
        .filter(SoftwareDeploymentOrder.quote_id == quote_id)
        .first()
    )


def create_deployment_from_quote(
    db: Session,
    quote: SoftwareQuote,
    user: User,
) -> SoftwareDeploymentOrder:
    if quote.status != "accepted":
        raise ValueError("Chỉ tạo đơn triển khai từ báo giá đã được khách chấp nhận.")

    existing = get_deployment_for_quote(db, quote.id)
    if existing:
        return existing

    lead = quote.lead
    deployment = SoftwareDeploymentOrder(
        lead_id=quote.lead_id,
        quote_id=quote.id,
        customer_name=quote.customer_name,
        phone=quote.phone,
        company_name=quote.company_name,
        package_id=quote.package_id,
        max_camera=quote.max_camera,
        max_scanner=quote.max_scanner,
        license_days=quote.license_days,
        deployment_status="waiting_payment",
        payment_status="unpaid",
        assigned_user_id=lead.assigned_user_id if lead else quote.created_by,
    )
    if lead:
        _set_lead_status(db, lead, "waiting_payment", user)

    db.add(deployment)
    try:
        db.commit()
        db.refresh(deployment)
        return deployment
    except IntegrityError:
        db.rollback()
        existing = get_deployment_for_quote(db, quote.id)
        if existing:
            return existing
        raise


def parse_deployment_payload(form_data: dict[str, object]) -> dict[str, object]:
    return {
        "payment_status": str(form_data.get("payment_status", "")).strip(),
        "deployment_status": str(form_data.get("deployment_status", "")).strip(),
        "machine_id": normalize_optional_text(str(form_data.get("machine_id", ""))),
        "license_key": normalize_optional_text(str(form_data.get("license_key", ""))),
        "expire_date": parse_optional_date(str(form_data.get("expire_date", ""))),
        "assigned_user_id": parse_optional_int(str(form_data.get("assigned_user_id", ""))),
        "note": normalize_optional_text(str(form_data.get("note", ""))),
    }


def parse_optional_date(value: str | None) -> date | None:
    clean_value = (value or "").strip()
    if not clean_value:
        return None
    try:
        return date.fromisoformat(clean_value)
    except ValueError as exc:
        raise ValueError("Ngày hết hạn license không hợp lệ.") from exc


def parse_optional_int(value: str | None) -> int | None:
    clean_value = (value or "").strip()
    if not clean_value:
        return None
    if not clean_value.isdigit():
        raise ValueError("Người phụ trách không hợp lệ.")
    return int(clean_value)


def update_deployment_order(
    db: Session,
    deployment: SoftwareDeploymentOrder,
    user: User,
    form_data: dict[str, object],
) -> SoftwareDeploymentOrder:
    parsed = parse_deployment_payload(form_data)
    can_manage = can_manage_software_deployments(user)

    deployment_status = str(parsed["deployment_status"])
    if deployment_status in DEPLOYMENT_STATUS_LABELS:
        deployment.deployment_status = deployment_status

    deployment.note = parsed["note"]

    if can_manage:
        payment_status = str(parsed["payment_status"])
        if payment_status in PAYMENT_STATUS_LABELS:
            deployment.payment_status = payment_status
        deployment.machine_id = parsed["machine_id"]
        deployment.license_key = parsed["license_key"]
        deployment.expire_date = parsed["expire_date"]
        deployment.assigned_user_id = parsed["assigned_user_id"]

    lead = deployment.lead
    if lead:
        if deployment.payment_status == "paid":
            _set_lead_status(db, lead, "closed", user)
        if deployment.deployment_status == "deployed":
            _set_lead_status(db, lead, "deployed", user)
            if lead.consultation_order:
                _set_order_status_if_needed(db, lead.consultation_order, "closed", user)

    db.add(deployment)
    db.commit()
    db.refresh(deployment)
    return deployment


def _set_lead_status(db: Session, lead: SoftwareLead, status: str, user: User | None) -> None:
    if status not in LEAD_STATUS_LABELS and status != "deployed":
        return
    lead.status = status
    if status == "waiting_payment" and lead.consultation_order:
        if lead.consultation_order.status not in ORDER_STATUS_KEEP_WHEN_ACCEPTED:
            _set_order_status_if_needed(db, lead.consultation_order, "quoted", user)
    db.add(lead)


def _set_order_status_if_needed(db: Session, order, new_status: str, user: User | None) -> None:
    old_status = order.status
    if old_status == new_status:
        return
    order.status = new_status
    db.add(
        OrderStatusLog(
            order_id=order.id,
            old_status=old_status,
            new_status=new_status,
            changed_by=user.id if user else None,
        )
    )
    db.add(order)


def count_deployments_by_status(db: Session, user: User, status: str) -> int:
    query = apply_deployment_scope(db.query(SoftwareDeploymentOrder), user)
    return query.filter(SoftwareDeploymentOrder.deployment_status == status).count()


def count_deployments_by_payment_status(db: Session, user: User, status: str) -> int:
    query = apply_deployment_scope(db.query(SoftwareDeploymentOrder), user)
    return query.filter(SoftwareDeploymentOrder.payment_status == status).count()


def count_license_expiring_soon(db: Session, user: User, days: int = 30) -> int:
    today = date.today()
    limit_date = today + timedelta(days=days)
    query = apply_deployment_scope(db.query(func.count(SoftwareDeploymentOrder.id)), user)
    return (
        query.filter(
            and_(
                SoftwareDeploymentOrder.license_key.isnot(None),
                SoftwareDeploymentOrder.expire_date.isnot(None),
                SoftwareDeploymentOrder.expire_date >= today,
                SoftwareDeploymentOrder.expire_date <= limit_date,
            )
        )
        .scalar()
        or 0
    )
