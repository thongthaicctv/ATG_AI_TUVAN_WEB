import json
from datetime import date, datetime, time

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.product import Product
from app.models.review import AITask, ReviewArticle
from app.models.user import User, utc_now
from app.services.ai_review_service import ReviewGenerationResult, generate_product_review_result
from app.services.product_service import PRODUCT_CATEGORY_LABELS
from app.services.slug_service import generate_unique_slug, is_slug_available, slugify
from app.services.software_consulting_service import normalize_optional_text


REVIEW_STATUS_OPTIONS = [
    ("draft", "Bản nháp", "secondary"),
    ("pending_review", "Chờ duyệt", "warning"),
    ("approved", "Đã duyệt", "info"),
    ("published", "Đã đăng", "success"),
    ("need_edit", "Cần sửa", "danger"),
    ("hidden", "Ẩn", "dark"),
]

AI_TASK_STATUS_OPTIONS = [
    ("pending", "Chờ xử lý", "secondary"),
    ("running", "Đang chạy", "primary"),
    ("completed", "Hoàn thành", "success"),
    ("failed", "Lỗi", "danger"),
]

REVIEW_STATUS_LABELS = {value: label for value, label, _ in REVIEW_STATUS_OPTIONS}
REVIEW_STATUS_BADGES = {value: badge for value, _, badge in REVIEW_STATUS_OPTIONS}
AI_TASK_STATUS_LABELS = {value: label for value, label, _ in AI_TASK_STATUS_OPTIONS}
AI_TASK_STATUS_BADGES = {value: badge for value, _, badge in AI_TASK_STATUS_OPTIONS}
REVIEW_STATUS_ACTIONS = {"approved", "published", "hidden", "need_edit"}
OPENCLAW_PRODUCT_REVIEW_STATUSES = {"pending_review", "approved", "published"}
OPENCLAW_EDITABLE_ARTICLE_STATUSES = {"draft", "pending_review", "need_edit"}


def can_manage_reviews(user: User) -> bool:
    return user.role in {"root", "admin"}


def serialize_product_for_ai(product: Product) -> dict[str, object]:
    return {
        "id": product.id,
        "name": product.name,
        "brand": product.brand,
        "category": product.category,
        "category_label": PRODUCT_CATEGORY_LABELS.get(product.category or "", product.category),
        "model": product.model,
        "short_description": product.short_description,
        "specs": product.specs,
        "price": str(product.price or 0),
        "image_url": product.image_url,
        "source_url": product.source_url,
        "advantages": product.advantages,
        "disadvantages": product.disadvantages,
        "target_user": product.target_user,
        "status": product.status,
    }


def review_generation_task_type(source: str = "admin") -> str:
    settings = get_settings()
    if source == "openclaw":
        return "openclaw_generate_review_ai" if settings.ai_enable else "openclaw_generate_review_mock"
    return "generate_product_review_ai" if settings.ai_enable else "generate_product_review_mock"


def serialize_ai_generation_input(product: Product, *, source: str) -> dict[str, object]:
    settings = get_settings()
    return {
        "source": source,
        "product": serialize_product_for_ai(product),
        "ai": {
            "enabled": settings.ai_enable,
            "provider": settings.ai_provider,
            "model": settings.ai_model,
            "timeout_seconds": settings.ai_timeout_seconds,
            "max_output_tokens": settings.ai_max_output_tokens,
            "temperature": settings.ai_temperature,
            "min_words": settings.ai_review_min_words,
            "language": settings.ai_review_language,
        },
    }


def serialize_ai_generation_output(
    article: ReviewArticle,
    payload: dict[str, str],
    result: ReviewGenerationResult,
) -> dict[str, object]:
    content = payload.get("content") or ""
    return {
        "article_id": article.id,
        "title": payload.get("title"),
        "summary": payload.get("summary"),
        "content_length": len(content),
        "status": article.status,
        "ai": {
            "mode": result.mode,
            "provider": result.provider,
            "model": result.model,
            "used_json_fallback": result.used_json_fallback,
        },
    }


def generate_review_from_product(
    db: Session,
    product: Product,
    *,
    source: str = "admin",
) -> ReviewArticle:
    task = AITask(
        task_type=review_generation_task_type(source),
        product_id=product.id,
        status="running",
        input_data=json.dumps(serialize_ai_generation_input(product, source=source), ensure_ascii=False),
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    try:
        result = generate_product_review_result(product)
        payload = result.payload
        article = ReviewArticle(
            product_id=product.id,
            title=payload["title"],
            slug=generate_unique_slug(db, payload["title"]),
            summary=payload.get("summary"),
            content=payload.get("content"),
            seo_title=payload.get("seo_title"),
            seo_description=payload.get("seo_description"),
            keywords=payload.get("keywords"),
            status="pending_review",
            ai_generated=True,
        )
        db.add(article)
        db.flush()

        task.article_id = article.id
        task.output_data = json.dumps(serialize_ai_generation_output(article, payload, result), ensure_ascii=False)
        task.status = "completed"
        task.completed_at = utc_now()
        db.add(task)
        db.commit()
        db.refresh(article)
        return article
    except Exception as exc:
        db.rollback()
        task = db.get(AITask, task.id)
        if task:
            task.status = "failed"
            task.error_message = str(exc)
            task.completed_at = utc_now()
            db.add(task)
            db.commit()
        raise


def list_review_articles(
    db: Session,
    *,
    keyword: str | None = None,
    status: str | None = None,
    ai_generated: str | None = None,
    category: str | None = None,
) -> list[ReviewArticle]:
    query = db.query(ReviewArticle).outerjoin(Product)

    clean_keyword = (keyword or "").strip()
    if clean_keyword:
        like_value = f"%{clean_keyword}%"
        query = query.filter(
            or_(
                ReviewArticle.title.like(like_value),
                ReviewArticle.content.like(like_value),
                Product.name.like(like_value),
            )
        )

    if status in REVIEW_STATUS_LABELS:
        query = query.filter(ReviewArticle.status == status)

    if ai_generated == "true":
        query = query.filter(ReviewArticle.ai_generated.is_(True))
    elif ai_generated == "false":
        query = query.filter(ReviewArticle.ai_generated.is_(False))

    if category in PRODUCT_CATEGORY_LABELS:
        query = query.filter(Product.category == category)

    return query.order_by(ReviewArticle.created_at.desc(), ReviewArticle.id.desc()).limit(300).all()


def list_reviews_for_product(db: Session, product_id: int) -> list[ReviewArticle]:
    return (
        db.query(ReviewArticle)
        .filter(ReviewArticle.product_id == product_id)
        .order_by(ReviewArticle.created_at.desc(), ReviewArticle.id.desc())
        .all()
    )


def list_published_reviews_for_product(db: Session, product_id: int) -> list[ReviewArticle]:
    return (
        db.query(ReviewArticle)
        .filter(
            ReviewArticle.product_id == product_id,
            ReviewArticle.status == "published",
        )
        .order_by(ReviewArticle.published_at.desc(), ReviewArticle.created_at.desc())
        .all()
    )


def get_review_article(db: Session, article_id: int) -> ReviewArticle | None:
    return db.query(ReviewArticle).filter(ReviewArticle.id == article_id).first()


def get_published_review_by_slug(db: Session, slug: str) -> ReviewArticle | None:
    return (
        db.query(ReviewArticle)
        .filter(
            ReviewArticle.slug == slug,
            ReviewArticle.status == "published",
        )
        .first()
    )


def list_published_reviews(db: Session) -> list[ReviewArticle]:
    return (
        db.query(ReviewArticle)
        .filter(ReviewArticle.status == "published")
        .order_by(ReviewArticle.published_at.desc(), ReviewArticle.created_at.desc())
        .limit(100)
        .all()
    )


def review_form_defaults(article: ReviewArticle) -> dict[str, object]:
    return {
        "title": article.title,
        "slug": article.slug,
        "summary": article.summary or "",
        "content": article.content or "",
        "seo_title": article.seo_title or "",
        "seo_description": article.seo_description or "",
        "keywords": article.keywords or "",
        "status": article.status,
    }


def parse_review_payload(
    db: Session,
    form_data: dict[str, object],
    *,
    article_id: int | None = None,
) -> tuple[dict[str, object], list[str]]:
    errors: list[str] = []
    title = str(form_data.get("title", "")).strip()
    if not title:
        errors.append("Vui lòng nhập tiêu đề bài review.")

    slug_raw = str(form_data.get("slug", "")).strip()
    slug = slugify(slug_raw)
    if not slug:
        errors.append("Vui lòng nhập slug.")
    elif not is_slug_available(db, slug, exclude_article_id=article_id):
        errors.append("Slug này đã tồn tại.")

    content = str(form_data.get("content", "")).strip()
    if not content:
        errors.append("Vui lòng nhập nội dung bài review.")

    status = str(form_data.get("status", "pending_review")).strip()
    if status not in REVIEW_STATUS_LABELS:
        status = "pending_review"

    parsed = {
        "title": title,
        "slug": slug,
        "summary": normalize_optional_text(str(form_data.get("summary", ""))),
        "content": content,
        "seo_title": normalize_optional_text(str(form_data.get("seo_title", ""))),
        "seo_description": normalize_optional_text(str(form_data.get("seo_description", ""))),
        "keywords": normalize_optional_text(str(form_data.get("keywords", ""))),
        "status": status,
    }
    return parsed, errors


def update_review_article(
    db: Session,
    article: ReviewArticle,
    form_data: dict[str, object],
) -> ReviewArticle:
    parsed, errors = parse_review_payload(db, form_data, article_id=article.id)
    if errors:
        raise ValueError("\n".join(errors))

    old_status = article.status
    for key, value in parsed.items():
        setattr(article, key, value)
    if article.status == "published" and old_status != "published" and not article.published_at:
        article.published_at = utc_now()
    if article.status != "published" and old_status == "published":
        article.published_at = None

    db.add(article)
    db.commit()
    db.refresh(article)
    return article


def update_review_status(db: Session, article: ReviewArticle, status: str) -> ReviewArticle:
    if status not in REVIEW_STATUS_ACTIONS:
        raise ValueError("Trạng thái bài review không hợp lệ.")

    article.status = status
    if status == "published" and not article.published_at:
        article.published_at = utc_now()
    elif status != "published":
        article.published_at = None

    db.add(article)
    db.commit()
    db.refresh(article)
    return article


def delete_review_article(db: Session, article: ReviewArticle) -> None:
    for task in article.ai_tasks:
        task.article_id = None
        db.add(task)
    db.delete(article)
    db.commit()


def count_reviews(db: Session, *, status: str | None = None) -> int:
    query = db.query(ReviewArticle)
    if status in REVIEW_STATUS_LABELS:
        query = query.filter(ReviewArticle.status == status)
    return query.count()


def count_failed_ai_tasks(db: Session) -> int:
    return db.query(AITask).filter(AITask.status == "failed").count()


def count_ai_tasks(
    db: Session,
    *,
    status: str | None = None,
    created_on: date | None = None,
) -> int:
    query = db.query(AITask)
    if status in AI_TASK_STATUS_LABELS:
        query = query.filter(AITask.status == status)
    if created_on:
        start_at = datetime.combine(created_on, time.min)
        end_at = datetime.combine(created_on, time.max)
        query = query.filter(AITask.created_at >= start_at, AITask.created_at <= end_at)
    return query.count()


def count_ai_tasks_today(db: Session) -> int:
    return count_ai_tasks(db, created_on=utc_now().date())


def list_ai_task_types(db: Session) -> list[str]:
    rows = (
        db.query(AITask.task_type)
        .filter(AITask.task_type.isnot(None), AITask.task_type != "")
        .group_by(AITask.task_type)
        .order_by(AITask.task_type.asc())
        .all()
    )
    return [row[0] for row in rows if row[0]]


def list_ai_tasks(
    db: Session,
    *,
    task_type: str | None = None,
    status: str | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
) -> list[AITask]:
    query = db.query(AITask)

    clean_task_type = (task_type or "").strip()
    if clean_task_type:
        query = query.filter(AITask.task_type == clean_task_type)

    if status in AI_TASK_STATUS_LABELS:
        query = query.filter(AITask.status == status)

    if created_from:
        query = query.filter(AITask.created_at >= datetime.combine(created_from, time.min))
    if created_to:
        query = query.filter(AITask.created_at <= datetime.combine(created_to, time.max))

    return query.order_by(AITask.created_at.desc(), AITask.id.desc()).limit(300).all()


def get_ai_task(db: Session, task_id: int) -> AITask | None:
    return db.query(AITask).filter(AITask.id == task_id).first()


def count_products_without_review(db: Session) -> int:
    reviewed_product_ids = db.query(ReviewArticle.product_id).filter(ReviewArticle.product_id.isnot(None))
    return (
        db.query(func.count(Product.id))
        .filter(Product.status == "active", Product.id.notin_(reviewed_product_ids))
        .scalar()
        or 0
    )


def serialize_product_for_openclaw(product: Product) -> dict[str, object]:
    return {
        "id": product.id,
        "name": product.name,
        "brand": product.brand or "",
        "model": product.model or "",
        "category": product.category or "",
        "short_description": product.short_description or "",
        "price": float(product.price or 0),
        "source_url": product.source_url or "",
    }


def serialize_product_detail_for_openclaw(product: Product) -> dict[str, object]:
    data = serialize_product_for_openclaw(product)
    data.update(
        {
            "specs": product.specs or "",
            "image_url": product.image_url or "",
            "advantages": product.advantages or "",
            "disadvantages": product.disadvantages or "",
            "target_user": product.target_user or "",
            "status": product.status,
            "created_at": product.created_at.isoformat() if product.created_at else None,
        }
    )
    return data


def list_products_pending_review_for_openclaw(
    db: Session,
    *,
    limit: int,
    category: str | None = None,
    brand: str | None = None,
) -> list[Product]:
    reviewed_product_ids = (
        db.query(ReviewArticle.product_id)
        .filter(
            ReviewArticle.product_id.isnot(None),
            ReviewArticle.status.in_(OPENCLAW_PRODUCT_REVIEW_STATUSES),
        )
        .subquery()
    )
    query = db.query(Product).filter(
        Product.status == "active",
        Product.id.notin_(db.query(reviewed_product_ids.c.product_id)),
    )

    if category in PRODUCT_CATEGORY_LABELS:
        query = query.filter(Product.category == category)

    clean_brand = (brand or "").strip()
    if clean_brand:
        query = query.filter(Product.brand == clean_brand)

    return query.order_by(Product.created_at.desc(), Product.id.desc()).limit(limit).all()


def serialize_article_for_openclaw(article: ReviewArticle) -> dict[str, object]:
    return {
        "id": article.id,
        "title": article.title,
        "slug": article.slug,
        "status": article.status,
        "admin_url": f"/admin/reviews/{article.id}",
        "public_url": f"/reviews/{article.slug}" if article.status == "published" else None,
    }


def create_openclaw_review_article(
    db: Session,
    payload: dict[str, object],
    *,
    allow_auto_publish: bool,
) -> ReviewArticle:
    product = db.get(Product, int(payload["product_id"]))
    if not product:
        raise ValueError("Product not found")

    status = str(payload.get("status") or "pending_review")
    if status == "published" and not allow_auto_publish:
        raise PermissionError("Auto publish is disabled")

    title = str(payload["title"]).strip()
    slug_value = str(payload.get("slug") or "").strip() or title
    article = ReviewArticle(
        product_id=product.id,
        title=title,
        slug=generate_unique_slug(db, slug_value),
        summary=normalize_optional_text(str(payload.get("summary", ""))),
        content=str(payload["content"]).strip(),
        seo_title=normalize_optional_text(str(payload.get("seo_title", ""))),
        seo_description=normalize_optional_text(str(payload.get("seo_description", ""))),
        keywords=normalize_optional_text(str(payload.get("keywords", ""))),
        status=status,
        ai_generated=True,
    )
    if status == "published":
        article.published_at = utc_now()

    db.add(article)
    db.flush()
    task = AITask(
        task_type="openclaw_create_review",
        product_id=product.id,
        article_id=article.id,
        input_data=json.dumps(payload, ensure_ascii=False),
        output_data=json.dumps(serialize_article_for_openclaw(article), ensure_ascii=False),
        status="completed",
        completed_at=utc_now(),
    )
    db.add(task)
    db.commit()
    db.refresh(article)
    return article


def update_openclaw_review_article(
    db: Session,
    article: ReviewArticle,
    payload: dict[str, object],
    *,
    allow_auto_publish: bool,
) -> ReviewArticle:
    if article.status not in OPENCLAW_EDITABLE_ARTICLE_STATUSES:
        raise PermissionError("Article cannot be updated by OpenClaw")

    requested_status = payload.get("status")
    if requested_status == "published" and not allow_auto_publish:
        raise PermissionError("Auto publish is disabled")

    if payload.get("title") is not None:
        article.title = str(payload["title"]).strip()
    if payload.get("slug") is not None:
        slug = slugify(str(payload["slug"]))
        if not slug or not is_slug_available(db, slug, exclude_article_id=article.id):
            raise ValueError("Slug is invalid or already exists")
        article.slug = slug
    if payload.get("summary") is not None:
        article.summary = normalize_optional_text(str(payload["summary"]))
    if payload.get("content") is not None:
        article.content = str(payload["content"]).strip()
    if payload.get("seo_title") is not None:
        article.seo_title = normalize_optional_text(str(payload["seo_title"]))
    if payload.get("seo_description") is not None:
        article.seo_description = normalize_optional_text(str(payload["seo_description"]))
    if payload.get("keywords") is not None:
        article.keywords = normalize_optional_text(str(payload["keywords"]))
    if requested_status is not None:
        article.status = str(requested_status)

    if article.status == "published" and not article.published_at:
        article.published_at = utc_now()
    elif article.status != "published":
        article.published_at = None

    db.add(article)
    task = AITask(
        task_type="openclaw_update_review",
        product_id=article.product_id,
        article_id=article.id,
        input_data=json.dumps(payload, ensure_ascii=False),
        output_data=json.dumps(serialize_article_for_openclaw(article), ensure_ascii=False),
        status="completed",
        completed_at=utc_now(),
    )
    db.add(task)
    db.commit()
    db.refresh(article)
    return article


def publish_openclaw_review_article(
    db: Session,
    article: ReviewArticle,
    *,
    allow_auto_publish: bool,
) -> ReviewArticle:
    if not allow_auto_publish:
        raise PermissionError("Auto publish is disabled")

    article.status = "published"
    article.published_at = utc_now()
    db.add(article)
    db.add(
        AITask(
            task_type="openclaw_publish_review",
            product_id=article.product_id,
            article_id=article.id,
            status="completed",
            output_data=json.dumps(serialize_article_for_openclaw(article), ensure_ascii=False),
            completed_at=utc_now(),
        )
    )
    db.commit()
    db.refresh(article)
    return article


def save_openclaw_task_report(db: Session, payload: dict[str, object]) -> AITask:
    status = str(payload.get("status") or "completed")
    task = AITask(
        task_type=str(payload["task_type"]).strip(),
        status=status,
        input_data=json.dumps(payload.get("input_data"), ensure_ascii=False),
        output_data=json.dumps(
            {
                "message": payload.get("message"),
                "output_data": payload.get("output_data"),
            },
            ensure_ascii=False,
        ),
        error_message=normalize_optional_text(str(payload.get("error_message", ""))),
        completed_at=utc_now() if status in {"completed", "failed"} else None,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task
