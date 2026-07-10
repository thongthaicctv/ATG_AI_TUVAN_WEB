from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.public import templates
from app.services.product_service import PRODUCT_CATEGORY_BADGES, PRODUCT_CATEGORY_LABELS
from app.services.review_service import get_published_review_by_slug, list_published_reviews


router = APIRouter(tags=["review-public"])


def review_not_found_response(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "base.html",
        {
            "page_title": "Không tìm thấy bài review",
            "error_status": 404,
            "error_message": "Bài review không tồn tại hoặc chưa được đăng.",
        },
        status_code=status.HTTP_404_NOT_FOUND,
    )


@router.get("/reviews", response_class=HTMLResponse)
async def public_review_list(
    request: Request,
    db: Session = Depends(get_db),
):
    articles = list_published_reviews(db)
    return templates.TemplateResponse(
        request,
        "reviews/list.html",
        {
            "page_title": "Bài review sản phẩm",
            "articles": articles,
        },
    )


@router.get("/reviews/{slug}", response_class=HTMLResponse)
async def public_review_detail(
    request: Request,
    slug: str,
    db: Session = Depends(get_db),
):
    article = get_published_review_by_slug(db, slug)
    if not article:
        return review_not_found_response(request)

    return templates.TemplateResponse(
        request,
        "reviews/detail.html",
        {
            "page_title": article.seo_title or article.title,
            "article": article,
            "category_labels": PRODUCT_CATEGORY_LABELS,
            "category_badges": PRODUCT_CATEGORY_BADGES,
        },
    )
