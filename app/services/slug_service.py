import re
import unicodedata

from sqlalchemy.orm import Session

from app.models.review import ReviewArticle


def slugify(value: str) -> str:
    value = value.replace("đ", "d").replace("Đ", "D")
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
    clean_value = ascii_value.lower()
    clean_value = re.sub(r"[^a-z0-9]+", "-", clean_value)
    clean_value = re.sub(r"-{2,}", "-", clean_value).strip("-")
    return clean_value or "bai-review"


def is_slug_available(
    db: Session,
    slug: str,
    *,
    exclude_article_id: int | None = None,
) -> bool:
    query = db.query(ReviewArticle).filter(ReviewArticle.slug == slug)
    if exclude_article_id:
        query = query.filter(ReviewArticle.id != exclude_article_id)
    return query.first() is None


def generate_unique_slug(
    db: Session,
    value: str,
    *,
    exclude_article_id: int | None = None,
) -> str:
    base_slug = slugify(value)
    if is_slug_available(db, base_slug, exclude_article_id=exclude_article_id):
        return base_slug

    suffix = 2
    while True:
        candidate = f"{base_slug}-{suffix}"
        if is_slug_available(db, candidate, exclude_article_id=exclude_article_id):
            return candidate
        suffix += 1
