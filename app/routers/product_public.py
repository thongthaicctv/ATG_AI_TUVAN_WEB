from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.public import templates
from app.services.product_service import (
    PRODUCT_CATEGORY_BADGES,
    PRODUCT_CATEGORY_LABELS,
    PRODUCT_CATEGORY_OPTIONS,
    get_public_product_by_id,
    list_product_brands,
    list_public_products,
)
from app.services.review_service import list_published_reviews_for_product


router = APIRouter(tags=["product-public"])


def redirect_to_san_pham(request: Request, path: str) -> RedirectResponse:
    query_string = request.url.query
    url = f"{path}?{query_string}" if query_string else path
    return RedirectResponse(url=url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)


def product_not_found_response(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "base.html",
        {
            "page_title": "Không tìm thấy sản phẩm",
            "error_status": 404,
            "error_message": "Sản phẩm không tồn tại hoặc chưa được hiển thị.",
        },
        status_code=status.HTTP_404_NOT_FOUND,
    )


@router.get("/products", response_class=HTMLResponse)
async def public_products_redirect(request: Request):
    return redirect_to_san_pham(request, "/san-pham")


@router.get("/products/{product_id}", response_class=HTMLResponse)
async def public_product_detail_redirect(request: Request, product_id: int):
    return redirect_to_san_pham(request, f"/san-pham/{product_id}")


@router.get("/san-pham", response_class=HTMLResponse)
async def public_product_list(
    request: Request,
    q: str = Query(default="", alias="q"),
    category: str = "",
    brand: str = "",
    db: Session = Depends(get_db),
):
    clean_q = q.strip()
    clean_brand = brand.strip()
    products = list_public_products(
        db,
        keyword=clean_q,
        category=category,
        brand=clean_brand,
    )
    return templates.TemplateResponse(
        request,
        "products/list.html",
        {
            "page_title": "Sản phẩm",
            "products": products,
            "brands": list_product_brands(db, status="active"),
            "category_options": PRODUCT_CATEGORY_OPTIONS,
            "category_labels": PRODUCT_CATEGORY_LABELS,
            "category_badges": PRODUCT_CATEGORY_BADGES,
            "filters": {
                "q": clean_q,
                "category": category,
                "brand": clean_brand,
            },
        },
    )


@router.get("/san-pham/{product_id}", response_class=HTMLResponse)
async def public_product_detail(
    request: Request,
    product_id: int,
    db: Session = Depends(get_db),
):
    product = get_public_product_by_id(db, product_id)
    if not product:
        return product_not_found_response(request)

    return templates.TemplateResponse(
        request,
        "products/detail.html",
        {
            "page_title": product.name,
            "product": product,
            "related_reviews": list_published_reviews_for_product(db, product.id),
            "category_labels": PRODUCT_CATEGORY_LABELS,
            "category_badges": PRODUCT_CATEGORY_BADGES,
        },
    )
