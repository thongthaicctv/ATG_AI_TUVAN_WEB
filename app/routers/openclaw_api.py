import logging
import secrets

from fastapi import APIRouter, Depends, Header, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.schemas.openclaw import (
    OpenClawArticleCreate,
    OpenClawArticleUpdate,
    OpenClawTaskReport,
)
from app.services.ai_provider_service import AIProviderConfigurationError, AIProviderError
from app.services.product_service import get_product_by_id
from app.services.review_service import (
    create_openclaw_review_article,
    generate_review_from_product,
    get_review_article,
    list_products_pending_review_for_openclaw,
    publish_openclaw_review_article,
    save_openclaw_task_report,
    serialize_article_for_openclaw,
    serialize_product_detail_for_openclaw,
    serialize_product_for_openclaw,
    update_openclaw_review_article,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/openclaw", tags=["openclaw-api"])


def json_error(error: str, http_status: int = status.HTTP_400_BAD_REQUEST) -> JSONResponse:
    return JSONResponse(
        status_code=http_status,
        content={"success": False, "error": error},
    )


def require_openclaw_api_key(
    authorization: str | None = Header(default=None),
) -> JSONResponse | None:
    settings = get_settings()
    expected_key = settings.openclaw_api_key.strip()
    prefix = "Bearer "
    if not authorization or not authorization.startswith(prefix) or not expected_key:
        return json_error("Unauthorized", status.HTTP_401_UNAUTHORIZED)

    provided_key = authorization[len(prefix):].strip()
    if not secrets.compare_digest(provided_key, expected_key):
        return json_error("Unauthorized", status.HTTP_401_UNAUTHORIZED)
    return None


@router.get("/health")
async def openclaw_health(auth_error: JSONResponse | None = Depends(require_openclaw_api_key)):
    if auth_error:
        return auth_error
    return {
        "success": True,
        "service": "ATG_AI_TUVAN_WEB_OPENCLAW_API",
        "status": "ok",
    }


@router.get("/products/pending-review")
async def openclaw_pending_review_products(
    limit: int | None = Query(default=None, ge=1),
    category: str = "",
    brand: str = "",
    auth_error: JSONResponse | None = Depends(require_openclaw_api_key),
    db: Session = Depends(get_db),
):
    if auth_error:
        return auth_error

    settings = get_settings()
    max_limit = max(settings.openclaw_max_products_per_request, 1)
    clean_limit = min(limit or max_limit, max_limit)
    try:
        products = list_products_pending_review_for_openclaw(
            db,
            limit=clean_limit,
            category=category,
            brand=brand,
        )
    except SQLAlchemyError as exc:
        logger.exception("OpenClaw pending products failed: %s", exc)
        return json_error("Could not load products")

    return {
        "success": True,
        "count": len(products),
        "products": [serialize_product_for_openclaw(product) for product in products],
    }


@router.get("/products/{product_id}")
async def openclaw_product_detail(
    product_id: int,
    auth_error: JSONResponse | None = Depends(require_openclaw_api_key),
    db: Session = Depends(get_db),
):
    if auth_error:
        return auth_error

    try:
        product = get_product_by_id(db, product_id)
    except SQLAlchemyError as exc:
        logger.exception("OpenClaw product detail failed: %s", exc)
        return json_error("Could not load product")
    if not product:
        return json_error("Product not found", status.HTTP_404_NOT_FOUND)

    return {
        "success": True,
        "product": serialize_product_detail_for_openclaw(product),
    }


@router.post("/products/{product_id}/generate-review")
async def openclaw_generate_review(
    product_id: int,
    auth_error: JSONResponse | None = Depends(require_openclaw_api_key),
    db: Session = Depends(get_db),
):
    if auth_error:
        return auth_error

    product = get_product_by_id(db, product_id)
    if not product:
        return json_error("Product not found", status.HTTP_404_NOT_FOUND)
    if product.status != "active":
        return json_error("Product is not active", status.HTTP_400_BAD_REQUEST)

    try:
        article = generate_review_from_product(db, product, source="openclaw")
    except AIProviderConfigurationError as exc:
        return json_error(str(exc), status.HTTP_400_BAD_REQUEST)
    except AIProviderError as exc:
        return json_error(str(exc), status.HTTP_502_BAD_GATEWAY)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("OpenClaw generate review failed: %s", exc)
        return json_error("Could not generate review")

    return {
        "success": True,
        "message": "Review generated",
        "article": serialize_article_for_openclaw(article),
    }


@router.post("/articles/create-draft")
async def openclaw_create_article_draft(
    payload: OpenClawArticleCreate,
    auth_error: JSONResponse | None = Depends(require_openclaw_api_key),
    db: Session = Depends(get_db),
):
    if auth_error:
        return auth_error

    settings = get_settings()
    try:
        article = create_openclaw_review_article(
            db,
            payload.model_dump(),
            allow_auto_publish=settings.openclaw_allow_auto_publish,
        )
    except PermissionError as exc:
        return json_error(str(exc), status.HTTP_403_FORBIDDEN)
    except ValueError as exc:
        http_status = status.HTTP_404_NOT_FOUND if str(exc) == "Product not found" else status.HTTP_400_BAD_REQUEST
        return json_error(str(exc), http_status)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("OpenClaw create article failed: %s", exc)
        return json_error("Could not create article")

    return {
        "success": True,
        "message": "Article draft created",
        "article": serialize_article_for_openclaw(article),
    }


@router.post("/articles/{article_id}/update")
async def openclaw_update_article(
    article_id: int,
    payload: OpenClawArticleUpdate,
    auth_error: JSONResponse | None = Depends(require_openclaw_api_key),
    db: Session = Depends(get_db),
):
    if auth_error:
        return auth_error

    article = get_review_article(db, article_id)
    if not article:
        return json_error("Article not found", status.HTTP_404_NOT_FOUND)

    settings = get_settings()
    try:
        article = update_openclaw_review_article(
            db,
            article,
            payload.model_dump(exclude_unset=True),
            allow_auto_publish=settings.openclaw_allow_auto_publish,
        )
    except PermissionError as exc:
        return json_error(str(exc), status.HTTP_403_FORBIDDEN)
    except ValueError as exc:
        return json_error(str(exc), status.HTTP_400_BAD_REQUEST)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("OpenClaw update article failed: %s", exc)
        return json_error("Could not update article")

    return {
        "success": True,
        "message": "Article updated",
        "article": serialize_article_for_openclaw(article),
    }


@router.post("/articles/{article_id}/publish")
async def openclaw_publish_article(
    article_id: int,
    auth_error: JSONResponse | None = Depends(require_openclaw_api_key),
    db: Session = Depends(get_db),
):
    if auth_error:
        return auth_error

    article = get_review_article(db, article_id)
    if not article:
        return json_error("Article not found", status.HTTP_404_NOT_FOUND)

    settings = get_settings()
    try:
        article = publish_openclaw_review_article(
            db,
            article,
            allow_auto_publish=settings.openclaw_allow_auto_publish,
        )
    except PermissionError:
        return json_error("Auto publish is disabled", status.HTTP_403_FORBIDDEN)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("OpenClaw publish article failed: %s", exc)
        return json_error("Could not publish article")

    return {
        "success": True,
        "message": "Article published",
        "article_id": article.id,
    }


@router.post("/tasks/report")
async def openclaw_task_report(
    payload: OpenClawTaskReport,
    auth_error: JSONResponse | None = Depends(require_openclaw_api_key),
    db: Session = Depends(get_db),
):
    if auth_error:
        return auth_error

    try:
        save_openclaw_task_report(db, payload.model_dump())
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("OpenClaw task report failed: %s", exc)
        return json_error("Could not save task report")

    return {
        "success": True,
        "message": "Task report saved",
    }
