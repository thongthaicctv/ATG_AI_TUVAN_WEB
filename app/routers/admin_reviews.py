from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.auth import require_login
from app.core.database import get_db
from app.models.user import User
from app.routers.public import templates
from app.services.ai_provider_service import AIProviderConfigurationError
from app.services.product_service import (
    PRODUCT_CATEGORY_OPTIONS,
    get_product_by_id,
)
from app.services.review_service import (
    REVIEW_STATUS_BADGES,
    REVIEW_STATUS_LABELS,
    REVIEW_STATUS_OPTIONS,
    can_manage_reviews,
    delete_review_article,
    generate_review_from_product,
    get_review_article,
    list_review_articles,
    review_form_defaults,
    update_review_article,
    update_review_status,
)


router = APIRouter(prefix="/admin", tags=["admin-reviews"])


def review_admin_context(current_user: User) -> dict:
    return {
        "current_user": current_user,
        "review_status_options": REVIEW_STATUS_OPTIONS,
        "review_status_labels": REVIEW_STATUS_LABELS,
        "review_status_badges": REVIEW_STATUS_BADGES,
        "category_options": PRODUCT_CATEGORY_OPTIONS,
        "can_manage_reviews": can_manage_reviews(current_user),
    }


def safe_admin_next_url(value: str | None, fallback: str = "/admin/reviews") -> str:
    if value and value.startswith("/admin/") and not value.startswith("//"):
        return value
    return fallback


def review_form_payload(form) -> dict[str, object]:
    return {
        "title": form.get("title", ""),
        "slug": form.get("slug", ""),
        "summary": form.get("summary", ""),
        "content": form.get("content", ""),
        "seo_title": form.get("seo_title", ""),
        "seo_description": form.get("seo_description", ""),
        "keywords": form.get("keywords", ""),
        "status": form.get("status", "pending_review"),
    }


@router.get("/reviews", response_class=HTMLResponse)
async def review_list(
    request: Request,
    keyword: str = "",
    status_filter: str = "",
    ai_generated_filter: str = "",
    category_filter: str = "",
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    articles = list_review_articles(
        db,
        keyword=keyword,
        status=status_filter,
        ai_generated=ai_generated_filter,
        category=category_filter,
    )
    context = review_admin_context(current_user)
    context.update(
        {
            "page_title": "Bài review",
            "articles": articles,
            "filters": {
                "keyword": keyword,
                "status_filter": status_filter,
                "ai_generated_filter": ai_generated_filter,
                "category_filter": category_filter,
            },
        }
    )
    return templates.TemplateResponse(request, "admin/reviews/list.html", context)


@router.post("/products/{product_id}/generate-review")
async def product_generate_review(
    product_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_reviews(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    product = get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    try:
        article = generate_review_from_product(db, product)
    except AIProviderConfigurationError as exc:
        db.rollback()
        error_code = "missing_ai_api_key" if "AI_API_KEY" in str(exc) else "ai_config"
        return RedirectResponse(
            url=f"/admin/products/{product_id}?review_error={error_code}",
            status_code=status.HTTP_303_SEE_OTHER,
        )
    except Exception:
        db.rollback()
        return RedirectResponse(
            url=f"/admin/products/{product_id}?review_error=generate_failed",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    return RedirectResponse(
        url=f"/admin/reviews/{article.id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/reviews/{article_id}", response_class=HTMLResponse)
async def review_detail(
    request: Request,
    article_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    article = get_review_article(db, article_id)
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    context = review_admin_context(current_user)
    context.update(
        {
            "page_title": article.title,
            "article": article,
        }
    )
    return templates.TemplateResponse(request, "admin/reviews/detail.html", context)


@router.get("/reviews/{article_id}/edit", response_class=HTMLResponse)
async def review_edit_form(
    request: Request,
    article_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_reviews(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    article = get_review_article(db, article_id)
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    context = review_admin_context(current_user)
    context.update(
        {
            "page_title": f"Sửa bài review #{article.id}",
            "article": article,
            "form_data": review_form_defaults(article),
            "errors": [],
        }
    )
    return templates.TemplateResponse(request, "admin/reviews/form.html", context)


@router.post("/reviews/{article_id}/edit", response_class=HTMLResponse)
async def review_edit(
    request: Request,
    article_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_reviews(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    article = get_review_article(db, article_id)
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    form = await request.form()
    form_data = review_form_payload(form)
    try:
        article = update_review_article(db, article, form_data)
    except ValueError as exc:
        context = review_admin_context(current_user)
        context.update(
            {
                "page_title": f"Sửa bài review #{article.id}",
                "article": article,
                "form_data": form_data,
                "errors": str(exc).splitlines(),
            }
        )
        return templates.TemplateResponse(
            request,
            "admin/reviews/form.html",
            context,
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except SQLAlchemyError:
        context = review_admin_context(current_user)
        context.update(
            {
                "page_title": f"Sửa bài review #{article.id}",
                "article": article,
                "form_data": form_data,
                "errors": ["Không thể cập nhật bài review. Vui lòng kiểm tra dữ liệu và thử lại."],
            }
        )
        return templates.TemplateResponse(
            request,
            "admin/reviews/form.html",
            context,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    return RedirectResponse(
        url=f"/admin/reviews/{article.id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/reviews/{article_id}/status")
async def review_status_update(
    request: Request,
    article_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_reviews(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    article = get_review_article(db, article_id)
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    form = await request.form()
    try:
        update_review_status(db, article, str(form.get("status_value", "")))
    except (SQLAlchemyError, ValueError):
        pass

    return RedirectResponse(
        url=f"/admin/reviews/{article_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/reviews/{article_id}/delete")
async def review_delete(
    request: Request,
    article_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_reviews(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    article = get_review_article(db, article_id)
    if not article:
        return RedirectResponse(url="/admin/reviews", status_code=status.HTTP_303_SEE_OTHER)

    form = await request.form()
    next_url = safe_admin_next_url(str(form.get("next_url", "")))

    try:
        delete_review_article(db, article)
    except SQLAlchemyError:
        db.rollback()
        return RedirectResponse(
            url=f"/admin/reviews/{article_id}",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    return RedirectResponse(url=next_url, status_code=status.HTTP_303_SEE_OTHER)
