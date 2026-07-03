from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.auth import require_login
from app.core.config import get_settings
from app.core.database import get_db
from app.models.user import User
from app.routers.public import templates
from app.services.software_consulting_service import list_all_packages
from app.services.software_deployment_service import (
    create_deployment_from_quote,
    get_deployment_for_quote,
)
from app.services.software_quote_service import (
    QUOTE_STATUS_BADGES,
    QUOTE_STATUS_LABELS,
    QUOTE_STATUS_OPTIONS,
    build_public_quote_url,
    can_manage_software_quotes,
    create_quote_from_lead,
    ensure_public_token,
    get_quote_create_context,
    get_software_quote_for_user,
    list_software_quotes,
    parse_quote_items_from_form,
    regenerate_public_token,
    update_quote_status,
    update_software_quote,
)


router = APIRouter(prefix="/admin", tags=["admin-software-quotes"])
settings = get_settings()


def quote_admin_context(current_user: User) -> dict:
    return {
        "current_user": current_user,
        "quote_status_options": QUOTE_STATUS_OPTIONS,
        "quote_status_labels": QUOTE_STATUS_LABELS,
        "quote_status_badges": QUOTE_STATUS_BADGES,
        "can_manage_quotes": can_manage_software_quotes(current_user),
    }


def quote_form_payload(form) -> dict[str, object]:
    return {
        "package_id": form.get("package_id", ""),
        "max_camera": form.get("max_camera", "0"),
        "max_scanner": form.get("max_scanner", "0"),
        "license_days": form.get("license_days", "365"),
        "software_price": form.get("software_price", "0"),
        "setup_fee": form.get("setup_fee", "0"),
        "customization_fee": form.get("customization_fee", "0"),
        "maintenance_fee": form.get("maintenance_fee", "0"),
        "discount": form.get("discount", "0"),
        "note": form.get("note", ""),
    }


@router.get("/software-quotes", response_class=HTMLResponse)
async def software_quote_list(
    request: Request,
    keyword: str = "",
    status_filter: str = "",
    package_filter: str = "",
    created_from: str = "",
    created_to: str = "",
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    quotes = list_software_quotes(
        db,
        current_user,
        keyword=keyword,
        status=status_filter,
        package_id=package_filter,
        created_from=created_from,
        created_to=created_to,
    )
    context = quote_admin_context(current_user)
    context.update(
        {
            "page_title": "Báo giá phần mềm",
            "quotes": quotes,
            "packages": list_all_packages(db),
            "public_quote_urls": {
                quote.id: build_public_quote_url(settings.site_url, quote) for quote in quotes
            },
            "filters": {
                "keyword": keyword,
                "status_filter": status_filter,
                "package_filter": package_filter,
                "created_from": created_from,
                "created_to": created_to,
            },
        }
    )
    return templates.TemplateResponse(request, "admin/software_quotes/list.html", context)


@router.get("/software-leads/{lead_id}/create-quote", response_class=HTMLResponse)
async def software_quote_create_form(
    request: Request,
    lead_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_software_quotes(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    lead, defaults = get_quote_create_context(db, lead_id, current_user)
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    context = quote_admin_context(current_user)
    context.update(
        {
            "page_title": "Tạo báo giá phần mềm",
            "lead": lead,
            "form_data": defaults,
            "packages": defaults["packages"],
            "errors": [],
        }
    )
    return templates.TemplateResponse(request, "admin/software_quotes/create.html", context)


@router.post("/software-leads/{lead_id}/create-quote", response_class=HTMLResponse)
async def software_quote_create(
    request: Request,
    lead_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_software_quotes(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    lead, defaults = get_quote_create_context(db, lead_id, current_user)
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    form = await request.form()
    form_data = quote_form_payload(form)
    try:
        quote = create_quote_from_lead(db, lead, current_user, form_data)
    except (SQLAlchemyError, ValueError) as exc:
        context = quote_admin_context(current_user)
        context.update(
            {
                "page_title": "Tạo báo giá phần mềm",
                "lead": lead,
                "form_data": {**defaults, **form_data},
                "packages": defaults["packages"],
                "errors": str(exc).splitlines(),
            }
        )
        return templates.TemplateResponse(
            request,
            "admin/software_quotes/create.html",
            context,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    return RedirectResponse(
        url=f"/admin/software-quotes/{quote.id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/software-quotes/{quote_id}", response_class=HTMLResponse)
async def software_quote_detail(
    request: Request,
    quote_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    quote = get_software_quote_for_user(db, quote_id, current_user)
    if not quote:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    quote = ensure_public_token(db, quote)

    context = quote_admin_context(current_user)
    context.update(
        {
            "page_title": f"Báo giá {quote.quote_code}",
            "quote": quote,
            "public_quote_url": build_public_quote_url(settings.site_url, quote),
            "deployment_order": get_deployment_for_quote(db, quote.id),
            "packages": list_all_packages(db),
            "errors": [],
        }
    )
    return templates.TemplateResponse(request, "admin/software_quotes/detail.html", context)


@router.post("/software-quotes/{quote_id}/update", response_class=HTMLResponse)
async def software_quote_update(
    request: Request,
    quote_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_software_quotes(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    quote = get_software_quote_for_user(db, quote_id, current_user)
    if not quote:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    form = await request.form()
    try:
        item_payloads = parse_quote_items_from_form(form)
        update_software_quote(db, quote, quote_form_payload(form), item_payloads)
    except (SQLAlchemyError, ValueError) as exc:
        context = quote_admin_context(current_user)
        context.update(
            {
                "page_title": f"Báo giá {quote.quote_code}",
                "quote": quote,
                "public_quote_url": build_public_quote_url(settings.site_url, quote),
                "deployment_order": get_deployment_for_quote(db, quote.id),
                "packages": list_all_packages(db),
                "errors": str(exc).splitlines(),
            }
        )
        return templates.TemplateResponse(
            request,
            "admin/software_quotes/detail.html",
            context,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    return RedirectResponse(
        url=f"/admin/software-quotes/{quote_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/software-quotes/{quote_id}/create-deployment")
async def software_quote_create_deployment(
    request: Request,
    quote_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_software_quotes(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    quote = get_software_quote_for_user(db, quote_id, current_user)
    if not quote:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    try:
        deployment = create_deployment_from_quote(db, quote, current_user)
    except (SQLAlchemyError, ValueError) as exc:
        db.rollback()
        quote = ensure_public_token(db, quote)
        context = quote_admin_context(current_user)
        context.update(
            {
                "page_title": f"Báo giá {quote.quote_code}",
                "quote": quote,
                "public_quote_url": build_public_quote_url(settings.site_url, quote),
                "deployment_order": get_deployment_for_quote(db, quote.id),
                "packages": list_all_packages(db),
                "errors": str(exc).splitlines(),
            }
        )
        return templates.TemplateResponse(
            request,
            "admin/software_quotes/detail.html",
            context,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    return RedirectResponse(
        url=f"/admin/software-deployments/{deployment.id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/software-quotes/{quote_id}/status")
async def software_quote_status_update(
    request: Request,
    quote_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_software_quotes(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    quote = get_software_quote_for_user(db, quote_id, current_user)
    if not quote:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    form = await request.form()
    try:
        update_quote_status(db, quote, current_user, str(form.get("status_value", "")))
    except (SQLAlchemyError, ValueError):
        pass

    return RedirectResponse(
        url=f"/admin/software-quotes/{quote_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/software-quotes/{quote_id}/regenerate-token")
async def software_quote_regenerate_token(
    quote_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_software_quotes(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    quote = get_software_quote_for_user(db, quote_id, current_user)
    if not quote:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    regenerate_public_token(db, quote)
    return RedirectResponse(
        url=f"/admin/software-quotes/{quote_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
