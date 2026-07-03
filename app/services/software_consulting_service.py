import logging
from decimal import Decimal, InvalidOperation

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.consultation import ConsultationOrder
from app.models.software import SoftwareLead, SoftwarePackage, SoftwareProduct
from app.models.user import User
from app.services.consultation_service import generate_order_code


logger = logging.getLogger(__name__)

PRODUCT_CODE = "ATG_RECORDER"
PRODUCT_NAME = "ATG Smart Recorder"
PRODUCT_DESCRIPTION = (
    "Phần mềm ghi hình tự động cho quầy bán hàng, đồng bộ video camera với "
    "mã đơn/scanner để tra cứu nhanh khi cần đối soát."
)

PACKAGE_SEED_DATA = [
    {
        "package_name": "Starter",
        "package_code": "STARTER",
        "max_camera": 4,
        "max_scanner": 4,
        "description": "Phù hợp cửa hàng nhỏ cần ghi hình và tra cứu cơ bản.",
    },
    {
        "package_name": "Standard",
        "package_code": "STANDARD",
        "max_camera": 16,
        "max_scanner": 16,
        "description": "Phù hợp cửa hàng có nhiều quầy, cần chỉ mục web hoặc truy cập từ xa.",
    },
    {
        "package_name": "Pro",
        "package_code": "PRO",
        "max_camera": 32,
        "max_scanner": 32,
        "description": "Phù hợp mô hình nhiều camera/scanner, cần báo cáo và quản trị nâng cao.",
    },
    {
        "package_name": "Enterprise",
        "package_code": "ENTERPRISE",
        "max_camera": 64,
        "max_scanner": 64,
        "description": "Phù hợp chuỗi, kho hoặc hệ thống cần mở rộng và tích hợp riêng.",
    },
]

PACKAGE_ORDER = ["STARTER", "STANDARD", "PRO", "ENTERPRISE"]

LEAD_STATUS_OPTIONS = [
    ("new", "Mới tạo", "primary"),
    ("contacted", "Đã liên hệ", "info"),
    ("consulting", "Đang tư vấn", "warning"),
    ("waiting_customer", "Chờ khách bổ sung", "secondary"),
    ("quoted", "Đã gửi báo giá", "dark"),
    ("waiting_payment", "Chờ thanh toán", "warning"),
    ("closed", "Đã chốt", "success"),
    ("deployed", "Đã triển khai", "success"),
    ("not_potential", "Không tiềm năng", "light"),
    ("cancelled", "Hủy", "danger"),
]

PACKAGE_STATUS_OPTIONS = [
    ("active", "Đang dùng"),
    ("inactive", "Tạm ẩn"),
]

BUSINESS_TYPE_OPTIONS = [
    "Cửa hàng bán lẻ",
    "Chuỗi cửa hàng",
    "Kho vận",
    "Nhà máy",
    "Văn phòng",
    "Khác",
]

LEAD_STATUS_LABELS = {value: label for value, label, _ in LEAD_STATUS_OPTIONS}
LEAD_STATUS_BADGES = {value: badge for value, _, badge in LEAD_STATUS_OPTIONS}
PACKAGE_STATUS_LABELS = {value: label for value, label in PACKAGE_STATUS_OPTIONS}


def can_manage_software_packages(user: User) -> bool:
    return user.role in {"root", "admin"}


def can_view_all_software_leads(user: User) -> bool:
    return user.role in {"root", "admin"}


def normalize_optional_text(value: str | None) -> str | None:
    clean_value = (value or "").strip()
    return clean_value or None


def parse_non_negative_int(value: str | int | None, field_label: str, errors: list[str]) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        parsed = int(str(value).strip())
    except ValueError:
        errors.append(f"{field_label} phải là số nguyên.")
        return None
    if parsed < 0:
        errors.append(f"{field_label} không được nhỏ hơn 0.")
        return None
    return parsed


def parse_money(value: str | Decimal | None, field_label: str) -> Decimal:
    if value is None or str(value).strip() == "":
        return Decimal("0.00")
    try:
        parsed = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{field_label} phải là số hợp lệ.") from exc
    if parsed < 0:
        raise ValueError(f"{field_label} không được nhỏ hơn 0.")
    return parsed


def ensure_software_catalog(db: Session) -> SoftwareProduct:
    product = db.query(SoftwareProduct).filter(SoftwareProduct.code == PRODUCT_CODE).first()
    if not product:
        product = SoftwareProduct(
            name=PRODUCT_NAME,
            code=PRODUCT_CODE,
            description=PRODUCT_DESCRIPTION,
            status="active",
        )
        db.add(product)
        db.flush()
    else:
        product.name = PRODUCT_NAME
        product.description = product.description or PRODUCT_DESCRIPTION
        product.status = product.status or "active"

    for package_data in PACKAGE_SEED_DATA:
        package = (
            db.query(SoftwarePackage)
            .filter(
                SoftwarePackage.product_id == product.id,
                SoftwarePackage.package_code == package_data["package_code"],
            )
            .first()
        )
        if not package:
            package = SoftwarePackage(
                product_id=product.id,
                package_name=package_data["package_name"],
                package_code=package_data["package_code"],
                max_camera=package_data["max_camera"],
                max_scanner=package_data["max_scanner"],
                license_days=365,
                description=package_data["description"],
                status="active",
            )
            db.add(package)
        else:
            package.package_name = package_data["package_name"]
            package.max_camera = package_data["max_camera"]
            package.max_scanner = package_data["max_scanner"]
            package.license_days = package.license_days or 365
            package.description = package.description or package_data["description"]
            package.status = package.status or "active"

    db.commit()
    db.refresh(product)
    return product


def ensure_software_catalog_on_startup() -> None:
    db = SessionLocal()
    try:
        ensure_software_catalog(db)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.warning("Could not seed software catalog: %s", exc)
    finally:
        db.close()


def list_active_packages(db: Session) -> list[SoftwarePackage]:
    ensure_software_catalog(db)
    return (
        db.query(SoftwarePackage)
        .join(SoftwareProduct)
        .filter(
            SoftwareProduct.code == PRODUCT_CODE,
            SoftwarePackage.status == "active",
        )
        .order_by(SoftwarePackage.max_camera.asc(), SoftwarePackage.id.asc())
        .all()
    )


def list_all_packages(db: Session) -> list[SoftwarePackage]:
    ensure_software_catalog(db)
    return (
        db.query(SoftwarePackage)
        .join(SoftwareProduct)
        .filter(SoftwareProduct.code == PRODUCT_CODE)
        .order_by(SoftwarePackage.max_camera.asc(), SoftwarePackage.id.asc())
        .all()
    )


def get_package_by_code(db: Session, package_code: str) -> SoftwarePackage | None:
    ensure_software_catalog(db)
    return (
        db.query(SoftwarePackage)
        .join(SoftwareProduct)
        .filter(
            SoftwareProduct.code == PRODUCT_CODE,
            SoftwarePackage.package_code == package_code,
        )
        .first()
    )


def get_package_by_id(db: Session, package_id: int) -> SoftwarePackage | None:
    return db.query(SoftwarePackage).filter(SoftwarePackage.id == package_id).first()


def recommend_package_code(
    *,
    camera_count: int,
    scanner_count: int,
    need_web_index: bool,
    need_remote_access: bool,
    need_mariadb: bool,
    need_multi_user: bool,
) -> str:
    largest_device_count = max(camera_count, scanner_count)
    if largest_device_count <= 4:
        package_code = "STARTER"
    elif largest_device_count <= 16:
        package_code = "STANDARD"
    elif largest_device_count <= 32:
        package_code = "PRO"
    else:
        package_code = "ENTERPRISE"

    if need_web_index or need_remote_access or need_mariadb or need_multi_user:
        current_index = PACKAGE_ORDER.index(package_code)
        package_code = PACKAGE_ORDER[min(current_index + 1, len(PACKAGE_ORDER) - 1)]

    return package_code


def build_rule_based_analysis(
    *,
    camera_count: int,
    scanner_count: int,
    orders_per_day: int | None,
    storage_days: int | None,
    need_web_index: bool,
    need_excel_report: bool,
    need_remote_access: bool,
    need_mariadb: bool,
    need_multi_user: bool,
    package: SoftwarePackage,
) -> str:
    needs = []
    if need_web_index:
        needs.append("tra cứu web theo mã đơn")
    if need_excel_report:
        needs.append("xuất báo cáo Excel")
    if need_remote_access:
        needs.append("truy cập từ xa")
    if need_mariadb:
        needs.append("lưu dữ liệu MariaDB")
    if need_multi_user:
        needs.append("nhiều tài khoản sử dụng")

    volume_parts = [f"{camera_count} camera", f"{scanner_count} scanner"]
    if orders_per_day is not None:
        volume_parts.append(f"khoảng {orders_per_day} đơn/ngày")
    if storage_days is not None:
        volume_parts.append(f"lưu video {storage_days} ngày")

    needs_text = ", ".join(needs) if needs else "chưa chọn nhu cầu nâng cao"
    return (
        "Phân tích theo quy tắc phase-4: hệ thống ghi nhận "
        f"{', '.join(volume_parts)}. Nhu cầu bổ sung: {needs_text}. "
        f"Đề xuất gói {package.package_name} vì giới hạn gói đáp ứng tối đa "
        f"{package.max_camera} camera và {package.max_scanner} scanner."
    )


def build_software_order_content(
    *,
    customer_name: str,
    company_name: str | None,
    province: str | None,
    business_type: str | None,
    camera_count: int,
    scanner_count: int,
    orders_per_day: int | None,
    storage_days: int | None,
    camera_brand: str | None,
    need_web_index: bool,
    need_excel_report: bool,
    need_remote_access: bool,
    need_mariadb: bool,
    need_multi_user: bool,
    current_problem: str | None,
    package: SoftwarePackage,
) -> str:
    yes_no = {True: "Có", False: "Không"}
    lines = [
        "Lead tư vấn phần mềm ghi hình tự động ATG Smart Recorder",
        f"Khách hàng: {customer_name}",
        f"Công ty/cửa hàng: {company_name or '-'}",
        f"Tỉnh/thành: {province or '-'}",
        f"Mô hình kinh doanh: {business_type or '-'}",
        f"Số camera: {camera_count}",
        f"Số scanner: {scanner_count}",
        f"Số đơn/ngày: {orders_per_day if orders_per_day is not None else '-'}",
        f"Số ngày lưu video: {storage_days if storage_days is not None else '-'}",
        f"Hãng camera: {camera_brand or '-'}",
        f"Cần web index: {yes_no[need_web_index]}",
        f"Cần Excel report: {yes_no[need_excel_report]}",
        f"Cần remote access: {yes_no[need_remote_access]}",
        f"Cần MariaDB: {yes_no[need_mariadb]}",
        f"Cần nhiều user: {yes_no[need_multi_user]}",
        f"Gói đề xuất: {package.package_name}",
    ]
    if current_problem:
        lines.append(f"Vấn đề hiện tại: {current_problem}")
    return "\n".join(lines)


def validate_software_lead_form(form_data: dict[str, object]) -> tuple[list[str], dict[str, object]]:
    errors: list[str] = []
    customer_name = str(form_data.get("customer_name", "")).strip()
    phone = str(form_data.get("phone", "")).strip()
    if not customer_name:
        errors.append("Vui lòng nhập họ tên.")
    if not phone:
        errors.append("Vui lòng nhập số điện thoại.")

    camera_count = parse_non_negative_int(form_data.get("camera_count"), "Số camera", errors)
    scanner_count = parse_non_negative_int(form_data.get("scanner_count"), "Số scanner", errors)
    orders_per_day = parse_non_negative_int(form_data.get("orders_per_day"), "Số đơn/ngày", errors)
    storage_days = parse_non_negative_int(form_data.get("storage_days"), "Số ngày lưu video", errors)

    if camera_count is None:
        errors.append("Vui lòng nhập số camera.")
        camera_count = 0
    elif camera_count <= 0:
        errors.append("Số camera phải lớn hơn 0.")

    if scanner_count is None:
        errors.append("Vui lòng nhập số scanner.")
        scanner_count = 0

    parsed_data = dict(form_data)
    parsed_data.update(
        {
            "customer_name": customer_name,
            "phone": phone,
            "zalo": normalize_optional_text(str(form_data.get("zalo", ""))),
            "email": normalize_optional_text(str(form_data.get("email", ""))),
            "company_name": normalize_optional_text(str(form_data.get("company_name", ""))),
            "province": normalize_optional_text(str(form_data.get("province", ""))),
            "business_type": normalize_optional_text(str(form_data.get("business_type", ""))),
            "camera_count": camera_count,
            "scanner_count": scanner_count,
            "orders_per_day": orders_per_day,
            "storage_days": storage_days,
            "camera_brand": normalize_optional_text(str(form_data.get("camera_brand", ""))),
            "current_problem": normalize_optional_text(str(form_data.get("current_problem", ""))),
        }
    )
    return errors, parsed_data


def create_software_lead(db: Session, form_data: dict[str, object]) -> SoftwareLead:
    errors, parsed = validate_software_lead_form(form_data)
    if errors:
        raise ValueError("\n".join(errors))

    package_code = recommend_package_code(
        camera_count=int(parsed["camera_count"]),
        scanner_count=int(parsed["scanner_count"]),
        need_web_index=bool(parsed.get("need_web_index")),
        need_remote_access=bool(parsed.get("need_remote_access")),
        need_mariadb=bool(parsed.get("need_mariadb")),
        need_multi_user=bool(parsed.get("need_multi_user")),
    )
    package = get_package_by_code(db, package_code)
    if not package:
        raise ValueError("Chưa có gói phần mềm phù hợp trong hệ thống.")

    ai_analysis = build_rule_based_analysis(
        camera_count=int(parsed["camera_count"]),
        scanner_count=int(parsed["scanner_count"]),
        orders_per_day=parsed["orders_per_day"],
        storage_days=parsed["storage_days"],
        need_web_index=bool(parsed.get("need_web_index")),
        need_excel_report=bool(parsed.get("need_excel_report")),
        need_remote_access=bool(parsed.get("need_remote_access")),
        need_mariadb=bool(parsed.get("need_mariadb")),
        need_multi_user=bool(parsed.get("need_multi_user")),
        package=package,
    )
    content = build_software_order_content(
        customer_name=str(parsed["customer_name"]),
        company_name=parsed["company_name"],
        province=parsed["province"],
        business_type=parsed["business_type"],
        camera_count=int(parsed["camera_count"]),
        scanner_count=int(parsed["scanner_count"]),
        orders_per_day=parsed["orders_per_day"],
        storage_days=parsed["storage_days"],
        camera_brand=parsed["camera_brand"],
        need_web_index=bool(parsed.get("need_web_index")),
        need_excel_report=bool(parsed.get("need_excel_report")),
        need_remote_access=bool(parsed.get("need_remote_access")),
        need_mariadb=bool(parsed.get("need_mariadb")),
        need_multi_user=bool(parsed.get("need_multi_user")),
        current_problem=parsed["current_problem"],
        package=package,
    )

    for _ in range(3):
        order = ConsultationOrder(
            order_code=generate_order_code(db),
            customer_name=str(parsed["customer_name"]),
            phone=str(parsed["phone"]),
            zalo=parsed["zalo"],
            email=parsed["email"],
            province=parsed["province"],
            topic="Tư vấn phần mềm ghi hình tự động",
            content=content,
            ai_summary=ai_analysis,
            ai_answer=f"Đề xuất ban đầu: gói {package.package_name}.",
            priority="normal",
            source="software_form",
            status="new",
        )
        lead = SoftwareLead(
            consultation_order=order,
            customer_name=str(parsed["customer_name"]),
            phone=str(parsed["phone"]),
            zalo=parsed["zalo"],
            email=parsed["email"],
            company_name=parsed["company_name"],
            province=parsed["province"],
            business_type=parsed["business_type"],
            camera_count=int(parsed["camera_count"]),
            scanner_count=int(parsed["scanner_count"]),
            orders_per_day=parsed["orders_per_day"],
            storage_days=parsed["storage_days"],
            camera_brand=parsed["camera_brand"],
            need_web_index=bool(parsed.get("need_web_index")),
            need_excel_report=bool(parsed.get("need_excel_report")),
            need_remote_access=bool(parsed.get("need_remote_access")),
            need_mariadb=bool(parsed.get("need_mariadb")),
            need_multi_user=bool(parsed.get("need_multi_user")),
            current_problem=parsed["current_problem"],
            suggested_package_id=package.id,
            ai_analysis=ai_analysis,
            status="new",
        )
        db.add(lead)
        try:
            db.commit()
            db.refresh(lead)
            return lead
        except IntegrityError:
            db.rollback()

    raise IntegrityError("Could not generate a unique consultation order code.", None, None)


def apply_software_lead_scope(query, user: User):
    if can_view_all_software_leads(user):
        return query
    return query.filter(SoftwareLead.assigned_user_id == user.id)


def list_software_leads(
    db: Session,
    user: User,
    *,
    keyword: str | None = None,
    status: str | None = None,
    package_id: str | None = None,
    assigned_user_id: str | None = None,
) -> list[SoftwareLead]:
    query = apply_software_lead_scope(db.query(SoftwareLead), user)

    clean_keyword = (keyword or "").strip()
    if clean_keyword:
        like_value = f"%{clean_keyword}%"
        query = query.filter(
            or_(
                SoftwareLead.customer_name.like(like_value),
                SoftwareLead.phone.like(like_value),
                SoftwareLead.company_name.like(like_value),
                SoftwareLead.current_problem.like(like_value),
            )
        )

    if status in LEAD_STATUS_LABELS:
        query = query.filter(SoftwareLead.status == status)

    clean_package_id = (package_id or "").strip()
    if clean_package_id.isdigit():
        query = query.filter(SoftwareLead.suggested_package_id == int(clean_package_id))

    clean_assigned_user_id = (assigned_user_id or "").strip()
    if can_view_all_software_leads(user) and clean_assigned_user_id.isdigit():
        query = query.filter(SoftwareLead.assigned_user_id == int(clean_assigned_user_id))

    return query.order_by(SoftwareLead.created_at.desc()).limit(200).all()


def get_software_lead_for_user(db: Session, lead_id: int, user: User) -> SoftwareLead | None:
    query = apply_software_lead_scope(db.query(SoftwareLead), user)
    return query.filter(SoftwareLead.id == lead_id).first()


def update_software_lead(
    db: Session,
    lead: SoftwareLead,
    *,
    status: str,
    assigned_user_id: str | None,
    suggested_package_id: str | None,
    ai_analysis: str | None,
) -> SoftwareLead:
    if status in LEAD_STATUS_LABELS:
        lead.status = status

    clean_assigned_user_id = (assigned_user_id or "").strip()
    lead.assigned_user_id = int(clean_assigned_user_id) if clean_assigned_user_id else None

    clean_package_id = (suggested_package_id or "").strip()
    lead.suggested_package_id = int(clean_package_id) if clean_package_id else None
    lead.ai_analysis = normalize_optional_text(ai_analysis)

    if lead.consultation_order:
        order_status = lead.status
        if lead.status == "waiting_payment":
            order_status = "quoted"
        elif lead.status == "deployed":
            order_status = "closed"
        lead.consultation_order.status = order_status
        lead.consultation_order.assigned_user_id = lead.assigned_user_id
        lead.consultation_order.ai_summary = lead.ai_analysis

    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


def count_software_leads_by_status(db: Session, user: User, status: str) -> int:
    query = apply_software_lead_scope(db.query(SoftwareLead), user)
    return query.filter(SoftwareLead.status == status).count()


def create_software_package(
    db: Session,
    *,
    package_name: str,
    package_code: str,
    max_camera: str,
    max_scanner: str,
    license_days: str,
    base_price: str,
    setup_fee: str,
    maintenance_fee: str,
    description: str,
    status: str,
) -> SoftwarePackage:
    product = ensure_software_catalog(db)
    errors: list[str] = []
    parsed_max_camera = parse_non_negative_int(max_camera, "Số camera tối đa", errors)
    parsed_max_scanner = parse_non_negative_int(max_scanner, "Số scanner tối đa", errors)
    parsed_license_days = parse_non_negative_int(license_days, "Số ngày license", errors)
    if errors:
        raise ValueError("\n".join(errors))
    if not package_name.strip():
        raise ValueError("Vui lòng nhập tên gói.")
    if not package_code.strip():
        raise ValueError("Vui lòng nhập mã gói.")

    package = SoftwarePackage(
        product_id=product.id,
        package_name=package_name.strip(),
        package_code=package_code.strip().upper(),
        max_camera=parsed_max_camera or 0,
        max_scanner=parsed_max_scanner or 0,
        license_days=parsed_license_days or 365,
        base_price=parse_money(base_price, "Giá license"),
        setup_fee=parse_money(setup_fee, "Phí cài đặt"),
        maintenance_fee=parse_money(maintenance_fee, "Phí bảo trì"),
        description=normalize_optional_text(description),
        status=status if status in PACKAGE_STATUS_LABELS else "active",
    )
    db.add(package)
    db.commit()
    db.refresh(package)
    return package


def update_software_package(
    db: Session,
    package: SoftwarePackage,
    *,
    package_name: str,
    package_code: str,
    max_camera: str,
    max_scanner: str,
    license_days: str,
    base_price: str,
    setup_fee: str,
    maintenance_fee: str,
    description: str,
    status: str,
) -> SoftwarePackage:
    errors: list[str] = []
    parsed_max_camera = parse_non_negative_int(max_camera, "Số camera tối đa", errors)
    parsed_max_scanner = parse_non_negative_int(max_scanner, "Số scanner tối đa", errors)
    parsed_license_days = parse_non_negative_int(license_days, "Số ngày license", errors)
    if errors:
        raise ValueError("\n".join(errors))
    if not package_name.strip():
        raise ValueError("Vui lòng nhập tên gói.")
    if not package_code.strip():
        raise ValueError("Vui lòng nhập mã gói.")

    package.package_name = package_name.strip()
    package.package_code = package_code.strip().upper()
    package.max_camera = parsed_max_camera or 0
    package.max_scanner = parsed_max_scanner or 0
    package.license_days = parsed_license_days or 365
    package.base_price = parse_money(base_price, "Giá license")
    package.setup_fee = parse_money(setup_fee, "Phí cài đặt")
    package.maintenance_fee = parse_money(maintenance_fee, "Phí bảo trì")
    package.description = normalize_optional_text(description)
    package.status = status if status in PACKAGE_STATUS_LABELS else "active"

    db.add(package)
    db.commit()
    db.refresh(package)
    return package
