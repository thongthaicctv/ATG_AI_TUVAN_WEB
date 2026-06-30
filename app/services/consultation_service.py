from datetime import datetime, timedelta, timezone

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.consultation import ConsultationOrder, OrderNote, OrderStatusLog
from app.models.user import User


TOPIC_CHOICES = [
    "Tư vấn phần mềm ghi hình tự động",
    "Tư vấn lắp camera",
    "Tư vấn mạng nội bộ",
    "Tư vấn WiFi doanh nghiệp",
    "Tư vấn máy tính văn phòng",
    "Tư vấn NAS/lưu trữ",
    "Khác",
]

STATUS_OPTIONS = [
    ("new", "Mới tạo", "primary"),
    ("contacted", "Đã liên hệ", "info"),
    ("consulting", "Đang tư vấn", "warning"),
    ("waiting_customer", "Chờ khách bổ sung", "secondary"),
    ("quoted", "Đã gửi báo giá", "dark"),
    ("closed", "Đã chốt", "success"),
    ("not_potential", "Không tiềm năng", "light"),
    ("cancelled", "Hủy", "danger"),
]

PRIORITY_OPTIONS = [
    ("low", "Thấp", "secondary"),
    ("normal", "Bình thường", "primary"),
    ("high", "Cao", "warning"),
    ("urgent", "Gấp", "danger"),
]

STATUS_LABELS = {value: label for value, label, _ in STATUS_OPTIONS}
STATUS_BADGES = {value: badge for value, _, badge in STATUS_OPTIONS}
PRIORITY_LABELS = {value: label for value, label, _ in PRIORITY_OPTIONS}
PRIORITY_BADGES = {value: badge for value, _, badge in PRIORITY_OPTIONS}
ORDER_CODE_TIMEZONE = timezone(timedelta(hours=7))


def can_view_all_orders(user: User) -> bool:
    return user.role in {"root", "admin"}


def validate_consultation_form(
    customer_name: str,
    phone: str,
    topic: str,
    content: str,
) -> list[str]:
    errors = []
    if not customer_name.strip():
        errors.append("Vui lòng nhập họ tên.")
    if not phone.strip():
        errors.append("Vui lòng nhập số điện thoại.")
    if not topic.strip():
        errors.append("Vui lòng chọn nhóm nhu cầu tư vấn.")
    if not content.strip():
        errors.append("Vui lòng nhập nội dung cần tư vấn.")
    return errors


def generate_order_code(db: Session, now: datetime | None = None) -> str:
    current_time = now or datetime.now(ORDER_CODE_TIMEZONE)
    prefix = f"TV{current_time:%Y%m%d}-"
    latest = (
        db.query(ConsultationOrder.order_code)
        .filter(ConsultationOrder.order_code.like(f"{prefix}%"))
        .order_by(ConsultationOrder.order_code.desc())
        .first()
    )
    next_number = 1
    if latest and latest[0]:
        try:
            next_number = int(latest[0].rsplit("-", 1)[1]) + 1
        except (IndexError, ValueError):
            next_number = 1
    return f"{prefix}{next_number:04d}"


def create_consultation_order(
    db: Session,
    *,
    customer_name: str,
    phone: str,
    zalo: str | None,
    email: str | None,
    province: str | None,
    topic: str,
    content: str,
) -> ConsultationOrder:
    for _ in range(3):
        order = ConsultationOrder(
            order_code=generate_order_code(db),
            customer_name=customer_name.strip(),
            phone=phone.strip(),
            zalo=(zalo or "").strip() or None,
            email=(email or "").strip() or None,
            province=(province or "").strip() or None,
            topic=topic.strip(),
            content=content.strip(),
            priority="normal",
            source="web_form",
            status="new",
        )
        db.add(order)
        try:
            db.commit()
            db.refresh(order)
            return order
        except IntegrityError:
            db.rollback()

    raise IntegrityError("Could not generate a unique consultation order code.", None, None)


def apply_user_scope(query, user: User):
    if can_view_all_orders(user):
        return query
    return query.filter(ConsultationOrder.assigned_user_id == user.id)


def list_consultation_orders(
    db: Session,
    user: User,
    *,
    keyword: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    source: str | None = None,
) -> list[ConsultationOrder]:
    query = apply_user_scope(db.query(ConsultationOrder), user)

    clean_keyword = (keyword or "").strip()
    if clean_keyword:
        like_value = f"%{clean_keyword}%"
        query = query.filter(
            or_(
                ConsultationOrder.customer_name.like(like_value),
                ConsultationOrder.phone.like(like_value),
                ConsultationOrder.content.like(like_value),
                ConsultationOrder.order_code.like(like_value),
            )
        )

    if status in STATUS_LABELS:
        query = query.filter(ConsultationOrder.status == status)
    if priority in PRIORITY_LABELS:
        query = query.filter(ConsultationOrder.priority == priority)
    if source:
        query = query.filter(ConsultationOrder.source == source.strip())

    return query.order_by(ConsultationOrder.created_at.desc()).limit(200).all()


def get_consultation_order_for_user(
    db: Session,
    order_id: int,
    user: User,
) -> ConsultationOrder | None:
    query = apply_user_scope(db.query(ConsultationOrder), user)
    return query.filter(ConsultationOrder.id == order_id).first()


def list_assignable_users(db: Session) -> list[User]:
    return (
        db.query(User)
        .filter(User.is_active.is_(True))
        .order_by(User.full_name.asc(), User.username.asc())
        .all()
    )


def update_consultation_order(
    db: Session,
    order: ConsultationOrder,
    user: User,
    *,
    status: str,
    priority: str,
    assigned_user_id: str | None,
    ai_summary: str | None,
    ai_answer: str | None,
) -> ConsultationOrder:
    old_status = order.status

    if status in STATUS_LABELS:
        order.status = status
    if priority in PRIORITY_LABELS:
        order.priority = priority

    clean_assigned_user_id = (assigned_user_id or "").strip()
    order.assigned_user_id = int(clean_assigned_user_id) if clean_assigned_user_id else None
    order.ai_summary = (ai_summary or "").strip() or None
    order.ai_answer = (ai_answer or "").strip() or None

    if old_status != order.status:
        db.add(
            OrderStatusLog(
                order=order,
                old_status=old_status,
                new_status=order.status,
                changed_by=user.id,
            )
        )

    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def add_order_note(
    db: Session,
    order: ConsultationOrder,
    user: User,
    note: str,
) -> OrderNote:
    clean_note = note.strip()
    if not clean_note:
        raise ValueError("Vui lòng nhập nội dung ghi chú.")

    order_note = OrderNote(
        order_id=order.id,
        user_id=user.id,
        note=clean_note,
    )
    db.add(order_note)
    db.commit()
    db.refresh(order_note)
    return order_note


def count_orders_by_status(db: Session, user: User, status: str) -> int:
    query = apply_user_scope(db.query(ConsultationOrder), user)
    return query.filter(ConsultationOrder.status == status).count()
