import secrets
from datetime import datetime
from decimal import Decimal
from urllib.parse import quote as url_quote

from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.consultation import OrderStatusLog
from app.models.software import SoftwareLead, SoftwarePackage, SoftwareQuote, SoftwareQuoteItem
from app.models.user import User, utc_now
from app.services.consultation_service import ORDER_CODE_TIMEZONE
from app.services.software_consulting_service import (
    LEAD_STATUS_LABELS,
    can_view_all_software_leads,
    get_software_lead_for_user,
    list_all_packages,
    normalize_optional_text,
    parse_money,
    parse_non_negative_int,
)


QUOTE_STATUS_OPTIONS = [
    ("draft", "Bản nháp", "secondary"),
    ("sent", "Đã gửi", "primary"),
    ("accepted", "Khách đồng ý", "success"),
    ("rejected", "Khách từ chối", "danger"),
    ("expired", "Hết hạn", "warning"),
    ("cancelled", "Hủy", "dark"),
]

QUOTE_STATUS_LABELS = {value: label for value, label, _ in QUOTE_STATUS_OPTIONS}
QUOTE_STATUS_BADGES = {value: badge for value, _, badge in QUOTE_STATUS_OPTIONS}
ORDER_STATUS_KEEP_WHEN_ACCEPTED = {"closed", "cancelled", "not_potential"}
CUSTOMER_ACCEPTABLE_STATUSES = {"draft", "sent"}


def can_manage_software_quotes(user: User) -> bool:
    return user.role in {"root", "admin"}


def calculate_quote_total(
    software_price: Decimal,
    setup_fee: Decimal,
    customization_fee: Decimal,
    maintenance_fee: Decimal,
    discount: Decimal,
) -> Decimal:
    total = software_price + setup_fee + customization_fee + maintenance_fee - discount
    return max(total, Decimal("0.00"))


def calculate_item_total(quantity: int, unit_price: Decimal) -> Decimal:
    return max(quantity, 0) * max(unit_price, Decimal("0.00"))


def generate_public_token() -> str:
    return secrets.token_urlsafe(32)


def ensure_public_token(db: Session, quote: SoftwareQuote) -> SoftwareQuote:
    if quote.public_token:
        return quote
    quote.public_token = generate_public_token()
    quote.public_token_created_at = utc_now()
    db.add(quote)
    db.commit()
    db.refresh(quote)
    return quote


def regenerate_public_token(db: Session, quote: SoftwareQuote) -> SoftwareQuote:
    quote.public_token = generate_public_token()
    quote.public_token_created_at = utc_now()
    db.add(quote)
    db.commit()
    db.refresh(quote)
    return quote


def build_public_quote_url(site_url: str, quote: SoftwareQuote) -> str:
    base_url = site_url.rstrip("/")
    if not quote.public_token:
        return ""
    quote_code = quote.quote_code.strip()
    return f"{base_url}/q/{url_quote(quote_code, safe='')}?token={quote.public_token}"


def is_valid_public_token(quote: SoftwareQuote | None, token: str | None) -> bool:
    if not quote or not quote.public_token or not token:
        return False
    return secrets.compare_digest(quote.public_token, token)


def get_public_quote_by_code_and_token(
    db: Session,
    quote_code: str,
    token: str | None,
) -> SoftwareQuote | None:
    clean_quote_code = quote_code.strip()
    quote_obj = db.query(SoftwareQuote).filter(SoftwareQuote.quote_code == clean_quote_code).first()
    if not is_valid_public_token(quote_obj, token):
        return None
    return quote_obj


def can_customer_accept_quote(quote: SoftwareQuote) -> bool:
    return quote.status in CUSTOMER_ACCEPTABLE_STATUSES


def generate_quote_code(db: Session, now: datetime | None = None) -> str:
    current_time = now or datetime.now(ORDER_CODE_TIMEZONE)
    prefix = f"BGPM{current_time:%Y%m%d}-"
    latest = (
        db.query(SoftwareQuote.quote_code)
        .filter(SoftwareQuote.quote_code.like(f"{prefix}%"))
        .order_by(SoftwareQuote.quote_code.desc())
        .first()
    )
    next_number = 1
    if latest and latest[0]:
        try:
            next_number = int(latest[0].rsplit("-", 1)[1]) + 1
        except (IndexError, ValueError):
            next_number = 1
    return f"{prefix}{next_number:04d}"


def apply_quote_scope(query, user: User):
    if can_view_all_software_leads(user):
        return query
    return query.join(SoftwareLead).filter(
        or_(
            SoftwareLead.assigned_user_id == user.id,
            SoftwareQuote.created_by == user.id,
        )
    )


def list_software_quotes(
    db: Session,
    user: User,
    *,
    keyword: str | None = None,
    status: str | None = None,
    package_id: str | None = None,
    created_from: str | None = None,
    created_to: str | None = None,
) -> list[SoftwareQuote]:
    query = apply_quote_scope(db.query(SoftwareQuote), user)

    clean_keyword = (keyword or "").strip()
    if clean_keyword:
        like_value = f"%{clean_keyword}%"
        query = query.filter(
            or_(
                SoftwareQuote.quote_code.like(like_value),
                SoftwareQuote.customer_name.like(like_value),
                SoftwareQuote.phone.like(like_value),
                SoftwareQuote.company_name.like(like_value),
            )
        )

    if status in QUOTE_STATUS_LABELS:
        query = query.filter(SoftwareQuote.status == status)

    clean_package_id = (package_id or "").strip()
    if clean_package_id.isdigit():
        query = query.filter(SoftwareQuote.package_id == int(clean_package_id))

    clean_created_from = (created_from or "").strip()
    if clean_created_from:
        try:
            from_date = datetime.strptime(clean_created_from, "%Y-%m-%d")
            query = query.filter(SoftwareQuote.created_at >= from_date)
        except ValueError:
            pass

    clean_created_to = (created_to or "").strip()
    if clean_created_to:
        try:
            to_date = datetime.strptime(clean_created_to, "%Y-%m-%d")
            query = query.filter(SoftwareQuote.created_at < to_date.replace(hour=23, minute=59, second=59))
        except ValueError:
            pass

    return query.order_by(SoftwareQuote.created_at.desc()).limit(200).all()


def get_software_quote_for_user(db: Session, quote_id: int, user: User) -> SoftwareQuote | None:
    query = apply_quote_scope(db.query(SoftwareQuote), user)
    return query.filter(SoftwareQuote.id == quote_id).first()


def get_quote_form_defaults(db: Session, lead: SoftwareLead) -> dict[str, object]:
    package = lead.suggested_package
    return {
        "customer_name": lead.customer_name,
        "phone": lead.phone,
        "company_name": lead.company_name or "",
        "package_id": package.id if package else "",
        "max_camera": package.max_camera if package else lead.camera_count,
        "max_scanner": package.max_scanner if package else lead.scanner_count,
        "license_days": package.license_days if package else 365,
        "software_price": package.base_price if package else Decimal("0.00"),
        "setup_fee": package.setup_fee if package else Decimal("0.00"),
        "customization_fee": Decimal("0.00"),
        "maintenance_fee": package.maintenance_fee if package else Decimal("0.00"),
        "discount": Decimal("0.00"),
        "note": "",
        "packages": list_all_packages(db),
    }


def parse_quote_payload(form_data: dict[str, object]) -> tuple[dict[str, object], list[str]]:
    errors: list[str] = []
    parsed_package_id = None
    clean_package_id = str(form_data.get("package_id", "")).strip()
    if clean_package_id.isdigit():
        parsed_package_id = int(clean_package_id)

    max_camera = parse_non_negative_int(form_data.get("max_camera"), "Số camera", errors)
    max_scanner = parse_non_negative_int(form_data.get("max_scanner"), "Số scanner", errors)
    license_days = parse_non_negative_int(form_data.get("license_days"), "Thời hạn license", errors)

    try:
        software_price = parse_money(str(form_data.get("software_price", "")), "Giá phần mềm")
        setup_fee = parse_money(str(form_data.get("setup_fee", "")), "Phí cài đặt")
        customization_fee = parse_money(str(form_data.get("customization_fee", "")), "Phí tùy biến")
        maintenance_fee = parse_money(str(form_data.get("maintenance_fee", "")), "Phí bảo trì")
        discount = parse_money(str(form_data.get("discount", "")), "Chiết khấu")
    except ValueError as exc:
        errors.append(str(exc))
        software_price = setup_fee = customization_fee = maintenance_fee = discount = Decimal("0.00")

    parsed = {
        "package_id": parsed_package_id,
        "max_camera": max_camera or 0,
        "max_scanner": max_scanner or 0,
        "license_days": license_days or 365,
        "software_price": software_price,
        "setup_fee": setup_fee,
        "customization_fee": customization_fee,
        "maintenance_fee": maintenance_fee,
        "discount": discount,
        "total_amount": calculate_quote_total(
            software_price,
            setup_fee,
            customization_fee,
            maintenance_fee,
            discount,
        ),
        "note": normalize_optional_text(str(form_data.get("note", ""))),
    }
    return parsed, errors


def build_default_quote_items(
    package: SoftwarePackage | None,
    *,
    software_price: Decimal,
    setup_fee: Decimal,
    customization_fee: Decimal,
    maintenance_fee: Decimal,
) -> list[SoftwareQuoteItem]:
    package_name = package.package_name if package else "ATG Smart Recorder"
    default_rows = [
        (f"License phần mềm ATG Smart Recorder gói {package_name}", software_price, "Theo gói phần mềm đã chọn"),
        ("Cài đặt và cấu hình hệ thống", setup_fee, "Cấu hình phần mềm theo số camera/scanner"),
        ("Hướng dẫn sử dụng", Decimal("0.00"), "Hướng dẫn thao tác tra cứu và vận hành"),
        ("Tùy biến báo cáo Excel", customization_fee, "Áp dụng khi khách cần mẫu báo cáo riêng"),
        ("Hỗ trợ kỹ thuật 12 tháng", maintenance_fee, "Hỗ trợ trong thời hạn license"),
    ]
    return [
        SoftwareQuoteItem(
            item_name=item_name,
            quantity=1,
            unit_price=unit_price,
            total_price=calculate_item_total(1, unit_price),
            note=note,
        )
        for item_name, unit_price, note in default_rows
    ]


def create_quote_from_lead(
    db: Session,
    lead: SoftwareLead,
    user: User,
    form_data: dict[str, object],
) -> SoftwareQuote:
    parsed, errors = parse_quote_payload(form_data)
    if errors:
        raise ValueError("\n".join(errors))

    package = db.query(SoftwarePackage).filter(SoftwarePackage.id == parsed["package_id"]).first() if parsed["package_id"] else None
    for _ in range(3):
        quote = SoftwareQuote(
            lead_id=lead.id,
            quote_code=generate_quote_code(db),
            customer_name=lead.customer_name,
            phone=lead.phone,
            company_name=lead.company_name,
            package_id=parsed["package_id"],
            max_camera=parsed["max_camera"],
            max_scanner=parsed["max_scanner"],
            license_days=parsed["license_days"],
            software_price=parsed["software_price"],
            setup_fee=parsed["setup_fee"],
            customization_fee=parsed["customization_fee"],
            maintenance_fee=parsed["maintenance_fee"],
            discount=parsed["discount"],
            total_amount=parsed["total_amount"],
            note=parsed["note"],
            status="draft",
            public_token=generate_public_token(),
            public_token_created_at=utc_now(),
            created_by=user.id,
        )
        quote.items = build_default_quote_items(
            package,
            software_price=parsed["software_price"],
            setup_fee=parsed["setup_fee"],
            customization_fee=parsed["customization_fee"],
            maintenance_fee=parsed["maintenance_fee"],
        )
        db.add(quote)
        try:
            db.commit()
            db.refresh(quote)
            return quote
        except IntegrityError:
            db.rollback()

    raise IntegrityError("Could not generate a unique software quote code.", None, None)


def parse_quote_items_from_form(form) -> list[dict[str, object]]:
    item_ids = form.getlist("item_id")
    item_names = form.getlist("item_name")
    quantities = form.getlist("quantity")
    unit_prices = form.getlist("unit_price")
    notes = form.getlist("item_note")
    delete_ids = {value for value in form.getlist("delete_item_id") if str(value).isdigit()}

    items: list[dict[str, object]] = []
    row_count = max(len(item_names), len(item_ids), len(quantities), len(unit_prices), len(notes))
    for index in range(row_count):
        item_id = item_ids[index] if index < len(item_ids) else ""
        item_name = item_names[index].strip() if index < len(item_names) else ""
        quantity_raw = quantities[index] if index < len(quantities) else "1"
        unit_price_raw = unit_prices[index] if index < len(unit_prices) else "0"
        note = notes[index].strip() if index < len(notes) else ""

        if item_id and item_id in delete_ids:
            items.append({"id": int(item_id), "delete": True})
            continue
        if not item_name:
            continue

        errors: list[str] = []
        quantity = parse_non_negative_int(quantity_raw, "Số lượng hạng mục", errors)
        if errors:
            raise ValueError("\n".join(errors))
        unit_price = parse_money(unit_price_raw, "Đơn giá hạng mục")
        items.append(
            {
                "id": int(item_id) if str(item_id).isdigit() else None,
                "item_name": item_name,
                "quantity": quantity or 0,
                "unit_price": unit_price,
                "total_price": calculate_item_total(quantity or 0, unit_price),
                "note": note or None,
                "delete": False,
            }
        )
    return items


def update_quote_items(db: Session, quote: SoftwareQuote, item_payloads: list[dict[str, object]]) -> None:
    existing = {item.id: item for item in quote.items}
    for payload in item_payloads:
        item_id = payload.get("id")
        if item_id and payload.get("delete"):
            item = existing.get(item_id)
            if item:
                db.delete(item)
            continue

        if item_id and item_id in existing:
            item = existing[item_id]
        else:
            item = SoftwareQuoteItem(quote_id=quote.id)
            db.add(item)

        item.item_name = str(payload["item_name"])
        item.quantity = int(payload["quantity"])
        item.unit_price = payload["unit_price"]
        item.total_price = payload["total_price"]
        item.note = payload["note"]


def update_software_quote(
    db: Session,
    quote: SoftwareQuote,
    form_data: dict[str, object],
    item_payloads: list[dict[str, object]],
) -> SoftwareQuote:
    parsed, errors = parse_quote_payload(form_data)
    if errors:
        raise ValueError("\n".join(errors))

    quote.package_id = parsed["package_id"]
    quote.max_camera = parsed["max_camera"]
    quote.max_scanner = parsed["max_scanner"]
    quote.license_days = parsed["license_days"]
    quote.software_price = parsed["software_price"]
    quote.setup_fee = parsed["setup_fee"]
    quote.customization_fee = parsed["customization_fee"]
    quote.maintenance_fee = parsed["maintenance_fee"]
    quote.discount = parsed["discount"]
    quote.total_amount = parsed["total_amount"]
    quote.note = parsed["note"]
    update_quote_items(db, quote, item_payloads)

    db.add(quote)
    db.commit()
    db.refresh(quote)
    return quote


def update_quote_status(
    db: Session,
    quote: SoftwareQuote,
    user: User,
    status: str,
) -> SoftwareQuote:
    if status not in QUOTE_STATUS_LABELS:
        raise ValueError("Trạng thái báo giá không hợp lệ.")

    quote.status = status
    lead = quote.lead
    if status == "sent":
        lead.status = "quoted"
        if lead.consultation_order:
            _set_order_status_if_needed(db, lead.consultation_order, "quoted", user)
    elif status == "accepted":
        lead.status = "waiting_payment"
        if lead.consultation_order and lead.consultation_order.status not in ORDER_STATUS_KEEP_WHEN_ACCEPTED:
            _set_order_status_if_needed(db, lead.consultation_order, "quoted", user)

    db.add(quote)
    db.add(lead)
    db.commit()
    db.refresh(quote)
    return quote


def accept_public_quote(
    db: Session,
    quote: SoftwareQuote,
    *,
    customer_ip: str | None,
    user_agent: str | None,
) -> SoftwareQuote:
    if not can_customer_accept_quote(quote):
        raise ValueError("Báo giá này không thể xác nhận.")

    quote.status = "accepted"
    quote.customer_accepted_at = utc_now()
    quote.customer_accept_ip = (customer_ip or "")[:100] or None
    quote.customer_accept_user_agent = user_agent or None

    lead = quote.lead
    lead.status = "waiting_payment"
    if lead.consultation_order and lead.consultation_order.status not in ORDER_STATUS_KEEP_WHEN_ACCEPTED:
        _set_order_status_if_needed(db, lead.consultation_order, "quoted", None)

    db.add(quote)
    db.add(lead)
    db.commit()
    db.refresh(quote)
    return quote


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


def count_quotes_by_status(db: Session, user: User, status: str) -> int:
    query = apply_quote_scope(db.query(SoftwareQuote), user)
    return query.filter(SoftwareQuote.status == status).count()


def sum_expected_revenue(db: Session, user: User) -> Decimal:
    query = apply_quote_scope(db.query(func.coalesce(func.sum(SoftwareQuote.total_amount), 0)), user)
    total = query.filter(SoftwareQuote.status.in_(["sent", "accepted"])).scalar()
    return Decimal(total or 0)


def get_quote_create_context(db: Session, lead_id: int, user: User) -> tuple[SoftwareLead | None, dict[str, object]]:
    lead = get_software_lead_for_user(db, lead_id, user)
    if not lead:
        return None, {}
    return lead, get_quote_form_defaults(db, lead)
