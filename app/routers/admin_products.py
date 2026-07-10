from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.auth import require_login
from app.core.database import get_db
from app.models.user import User
from app.routers.public import templates
from app.services.product_service import (
    PRODUCT_CATEGORY_BADGES,
    PRODUCT_CATEGORY_LABELS,
    PRODUCT_CATEGORY_OPTIONS,
    PRODUCT_STATUS_BADGES,
    PRODUCT_STATUS_LABELS,
    PRODUCT_STATUS_OPTIONS,
    can_manage_products,
    create_product,
    get_product_by_id,
    list_product_brands,
    list_products,
    soft_delete_product,
    update_product,
)
from app.services.review_service import (
    REVIEW_STATUS_BADGES,
    REVIEW_STATUS_LABELS,
    can_manage_reviews,
    list_reviews_for_product,
)


router = APIRouter(prefix="/admin", tags=["admin-products"])


def product_admin_context(current_user: User) -> dict:
    return {
        "current_user": current_user,
        "category_options": PRODUCT_CATEGORY_OPTIONS,
        "category_labels": PRODUCT_CATEGORY_LABELS,
        "category_badges": PRODUCT_CATEGORY_BADGES,
        "product_status_options": PRODUCT_STATUS_OPTIONS,
        "product_status_labels": PRODUCT_STATUS_LABELS,
        "product_status_badges": PRODUCT_STATUS_BADGES,
        "can_manage_products": can_manage_products(current_user),
        "can_manage_reviews": can_manage_reviews(current_user),
        "review_status_labels": REVIEW_STATUS_LABELS,
        "review_status_badges": REVIEW_STATUS_BADGES,
    }


def product_form_payload(form) -> dict[str, object]:
    return {
        "name": form.get("name", ""),
        "brand": form.get("brand", ""),
        "category": form.get("category", ""),
        "model": form.get("model", ""),
        "short_description": form.get("short_description", ""),
        "specs": form.get("specs", ""),
        "price": form.get("price", "0"),
        "image_url": form.get("image_url", ""),
        "source_url": form.get("source_url", ""),
        "advantages": form.get("advantages", ""),
        "disadvantages": form.get("disadvantages", ""),
        "target_user": form.get("target_user", ""),
        "status": form.get("status", "active"),
    }


def product_form_context(
    request: Request,
    current_user: User,
    *,
    mode: str,
    product=None,
    form_data: dict | None = None,
    errors: list[str] | None = None,
):
    if form_data is None:
        form_data = {"status": "active"}
    context = product_admin_context(current_user)
    context.update(
        {
            "request": request,
            "page_title": "Sản phẩm",
            "mode": mode,
            "product": product,
            "form_data": form_data,
            "errors": errors or [],
        }
    )
    return context


def warning_messages(warning: str, review_error: str = "") -> list[str]:
    messages = []
    if warning == "duplicate_model":
        messages.append("?? l?u. L?u ?: model v? h?ng n?y ?? c? s?n ph?m kh?c trong h? th?ng.")
    if review_error == "missing_ai_api_key":
        messages.append("Ch?a c?u h?nh AI_API_KEY. H?y th?m API key v?o file .env ho?c t?t AI_ENABLE ?? d?ng mock/template.")
    elif review_error == "ai_config":
        messages.append("C?u h?nh AI th?t ch?a h?p l?. Vui l?ng ki?m tra AI_PROVIDER, AI_MODEL v? AI_API_KEY trong file .env.")
    elif review_error == "generate_failed":
        messages.append("Kh?ng th? t?o b?i review b?ng AI. Vui l?ng ki?m tra AI Tasks ?? xem chi ti?t l?i.")
    return messages



@router.get("/products", response_class=HTMLResponse)
async def product_list(
    request: Request,
    keyword: str = "",
    category_filter: str = "",
    brand_filter: str = "",
    status_filter: str = "",
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    products = list_products(
        db,
        keyword=keyword,
        category=category_filter,
        brand=brand_filter,
        status=status_filter,
    )
    context = product_admin_context(current_user)
    context.update(
        {
            "page_title": "Sản phẩm",
            "products": products,
            "brands": list_product_brands(db),
            "filters": {
                "keyword": keyword,
                "category_filter": category_filter,
                "brand_filter": brand_filter,
                "status_filter": status_filter,
            },
        }
    )
    return templates.TemplateResponse(request, "admin/products/list.html", context)


@router.get("/products/create", response_class=HTMLResponse)
async def product_create_form(
    request: Request,
    current_user: User = Depends(require_login),
):
    if not can_manage_products(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    return templates.TemplateResponse(
        request,
        "admin/products/form.html",
        product_form_context(request, current_user, mode="create"),
    )


@router.post("/products/create", response_class=HTMLResponse)
async def product_create(
    request: Request,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_products(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)

    form = await request.form()
    form_data = product_form_payload(form)
    try:
        product, warnings = create_product(db, form_data)
    except ValueError as exc:
        return templates.TemplateResponse(
            request,
            "admin/products/form.html",
            product_form_context(
                request,
                current_user,
                mode="create",
                form_data=form_data,
                errors=str(exc).splitlines(),
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except SQLAlchemyError:
        return templates.TemplateResponse(
            request,
            "admin/products/form.html",
            product_form_context(
                request,
                current_user,
                mode="create",
                form_data=form_data,
                errors=["Không thể lưu sản phẩm. Vui lòng kiểm tra dữ liệu và thử lại."],
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    warning_query = "?warning=duplicate_model" if warnings else ""
    return RedirectResponse(
        url=f"/admin/products/{product.id}{warning_query}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/products/{product_id}", response_class=HTMLResponse)
async def product_detail(
    request: Request,
    product_id: int,
    warning: str = "",
    review_error: str = "",
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    product = get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    context = product_admin_context(current_user)
    context.update(
        {
            "page_title": product.name,
            "product": product,
            "warnings": warning_messages(warning, review_error),
            "review_articles": list_reviews_for_product(db, product.id),
        }
    )
    return templates.TemplateResponse(request, "admin/products/detail.html", context)


@router.get("/products/{product_id}/edit", response_class=HTMLResponse)
async def product_edit_form(
    request: Request,
    product_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_products(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    product = get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    form_data = {
        "name": product.name,
        "brand": product.brand or "",
        "category": product.category or "",
        "model": product.model or "",
        "short_description": product.short_description or "",
        "specs": product.specs or "",
        "price": product.price,
        "image_url": product.image_url or "",
        "source_url": product.source_url or "",
        "advantages": product.advantages or "",
        "disadvantages": product.disadvantages or "",
        "target_user": product.target_user or "",
        "status": product.status,
    }
    return templates.TemplateResponse(
        request,
        "admin/products/form.html",
        product_form_context(
            request,
            current_user,
            mode="edit",
            product=product,
            form_data=form_data,
        ),
    )


@router.post("/products/{product_id}/edit", response_class=HTMLResponse)
async def product_edit(
    request: Request,
    product_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_products(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    product = get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    form = await request.form()
    form_data = product_form_payload(form)
    try:
        product, warnings = update_product(db, product, form_data)
    except ValueError as exc:
        return templates.TemplateResponse(
            request,
            "admin/products/form.html",
            product_form_context(
                request,
                current_user,
                mode="edit",
                product=product,
                form_data=form_data,
                errors=str(exc).splitlines(),
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except SQLAlchemyError:
        return templates.TemplateResponse(
            request,
            "admin/products/form.html",
            product_form_context(
                request,
                current_user,
                mode="edit",
                product=product,
                form_data=form_data,
                errors=["Không thể cập nhật sản phẩm. Vui lòng kiểm tra dữ liệu và thử lại."],
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    warning_query = "?warning=duplicate_model" if warnings else ""
    return RedirectResponse(
        url=f"/admin/products/{product.id}{warning_query}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/products/{product_id}/delete")
async def product_delete(
    product_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_products(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    product = get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    try:
        soft_delete_product(db, product)
    except SQLAlchemyError:
        pass
    return RedirectResponse(url="/admin/products", status_code=status.HTTP_303_SEE_OTHER)
