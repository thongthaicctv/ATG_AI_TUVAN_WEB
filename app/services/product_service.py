from decimal import Decimal

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.product import Product
from app.models.user import User
from app.services.software_consulting_service import normalize_optional_text, parse_money


PRODUCT_CATEGORY_OPTIONS = [
    ("camera_ip", "Camera IP", "primary"),
    ("camera_wifi", "Camera WiFi", "info"),
    ("dau_ghi", "Đầu ghi hình", "dark"),
    ("switch_poe", "Switch PoE", "success"),
    ("router", "Router", "warning"),
    ("modem", "Modem", "secondary"),
    ("wifi_ap", "WiFi Access Point", "primary"),
    ("nas", "NAS / Lưu trữ", "success"),
    ("may_tinh", "Máy tính văn phòng", "info"),
    ("laptop", "Laptop", "warning"),
    ("linh_kien_mang", "Linh kiện mạng", "secondary"),
    ("khac", "Khác", "light"),
]

PRODUCT_STATUS_OPTIONS = [
    ("active", "Đang bán", "success"),
    ("inactive", "Tạm ẩn", "secondary"),
    ("discontinued", "Ngừng bán", "danger"),
    ("draft", "Nháp", "warning"),
]

PRODUCT_CATEGORY_LABELS = {value: label for value, label, _ in PRODUCT_CATEGORY_OPTIONS}
PRODUCT_CATEGORY_BADGES = {value: badge for value, _, badge in PRODUCT_CATEGORY_OPTIONS}
PRODUCT_STATUS_LABELS = {value: label for value, label, _ in PRODUCT_STATUS_OPTIONS}
PRODUCT_STATUS_BADGES = {value: badge for value, _, badge in PRODUCT_STATUS_OPTIONS}


def can_manage_products(user: User) -> bool:
    return user.role in {"root", "admin"}


def normalize_product_form(form_data: dict[str, object]) -> tuple[dict[str, object], list[str]]:
    errors: list[str] = []
    name = str(form_data.get("name", "")).strip()
    if not name:
        errors.append("Vui lòng nhập tên sản phẩm.")

    category = str(form_data.get("category", "")).strip()
    if category not in PRODUCT_CATEGORY_LABELS:
        errors.append("Danh mục sản phẩm không hợp lệ.")

    status = str(form_data.get("status", "active")).strip()
    if status not in PRODUCT_STATUS_LABELS:
        status = "active"

    try:
        price = parse_money(str(form_data.get("price", "0")), "Giá tham khảo")
    except ValueError as exc:
        errors.append(str(exc))
        price = Decimal("0.00")

    parsed = {
        "name": name,
        "brand": normalize_optional_text(str(form_data.get("brand", ""))),
        "category": category,
        "model": normalize_optional_text(str(form_data.get("model", ""))),
        "short_description": normalize_optional_text(str(form_data.get("short_description", ""))),
        "specs": normalize_optional_text(str(form_data.get("specs", ""))),
        "price": price,
        "image_url": normalize_optional_text(str(form_data.get("image_url", ""))),
        "source_url": normalize_optional_text(str(form_data.get("source_url", ""))),
        "advantages": normalize_optional_text(str(form_data.get("advantages", ""))),
        "disadvantages": normalize_optional_text(str(form_data.get("disadvantages", ""))),
        "target_user": normalize_optional_text(str(form_data.get("target_user", ""))),
        "status": status,
    }
    return parsed, errors


def list_products(
    db: Session,
    *,
    keyword: str | None = None,
    category: str | None = None,
    brand: str | None = None,
    status: str | None = None,
) -> list[Product]:
    query = db.query(Product)

    clean_keyword = (keyword or "").strip()
    if clean_keyword:
        like_value = f"%{clean_keyword}%"
        query = query.filter(
            or_(
                Product.name.like(like_value),
                Product.brand.like(like_value),
                Product.model.like(like_value),
                Product.short_description.like(like_value),
                Product.specs.like(like_value),
            )
        )

    if category in PRODUCT_CATEGORY_LABELS:
        query = query.filter(Product.category == category)

    clean_brand = (brand or "").strip()
    if clean_brand:
        query = query.filter(Product.brand == clean_brand)

    if status in PRODUCT_STATUS_LABELS:
        query = query.filter(Product.status == status)

    return query.order_by(Product.created_at.desc(), Product.id.desc()).limit(300).all()


def list_public_products(
    db: Session,
    *,
    keyword: str | None = None,
    category: str | None = None,
    brand: str | None = None,
) -> list[Product]:
    return list_products(
        db,
        keyword=keyword,
        category=category,
        brand=brand,
        status="active",
    )


def list_product_brands(db: Session, *, status: str | None = None) -> list[str]:
    query = db.query(Product.brand).filter(Product.brand.isnot(None), Product.brand != "")
    if status in PRODUCT_STATUS_LABELS:
        query = query.filter(Product.status == status)

    rows = query.group_by(Product.brand).order_by(Product.brand.asc()).all()
    return [row[0] for row in rows if row[0]]


def get_product_by_id(db: Session, product_id: int) -> Product | None:
    return db.query(Product).filter(Product.id == product_id).first()


def get_public_product_by_id(db: Session, product_id: int) -> Product | None:
    return (
        db.query(Product)
        .filter(
            Product.id == product_id,
            Product.status == "active",
        )
        .first()
    )


def find_duplicate_model(
    db: Session,
    *,
    brand: str | None,
    model: str | None,
    exclude_product_id: int | None = None,
) -> Product | None:
    clean_brand = (brand or "").strip()
    clean_model = (model or "").strip()
    if not clean_brand or not clean_model:
        return None

    query = db.query(Product).filter(
        func.lower(Product.brand) == clean_brand.lower(),
        func.lower(Product.model) == clean_model.lower(),
    )
    if exclude_product_id:
        query = query.filter(Product.id != exclude_product_id)
    return query.first()


def create_product(db: Session, form_data: dict[str, object]) -> tuple[Product, list[str]]:
    parsed, errors = normalize_product_form(form_data)
    if errors:
        raise ValueError("\n".join(errors))

    duplicate = find_duplicate_model(db, brand=parsed["brand"], model=parsed["model"])
    product = Product(**parsed)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product, duplicate_warning(duplicate)


def update_product(
    db: Session,
    product: Product,
    form_data: dict[str, object],
) -> tuple[Product, list[str]]:
    parsed, errors = normalize_product_form(form_data)
    if errors:
        raise ValueError("\n".join(errors))

    duplicate = find_duplicate_model(
        db,
        brand=parsed["brand"],
        model=parsed["model"],
        exclude_product_id=product.id,
    )
    for key, value in parsed.items():
        setattr(product, key, value)

    db.add(product)
    db.commit()
    db.refresh(product)
    return product, duplicate_warning(duplicate)


def soft_delete_product(db: Session, product: Product) -> Product:
    product.status = "inactive"
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def duplicate_warning(duplicate: Product | None) -> list[str]:
    if not duplicate:
        return []
    return [
        f"Đã lưu. Lưu ý: model này đã tồn tại ở sản phẩm #{duplicate.id} cùng hãng.",
    ]


def count_products(db: Session, *, status: str | None = None) -> int:
    query = db.query(Product)
    if status in PRODUCT_STATUS_LABELS:
        query = query.filter(Product.status == status)
    return query.count()


def count_products_without_review(db: Session) -> int:
    return count_products(db, status="active")
