from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.auth import require_login
from app.core.database import get_db
from app.models.user import User
from app.routers.public import templates
from app.services.consultation_service import list_assignable_users
from app.services.software_consulting_service import (
    LEAD_STATUS_BADGES,
    LEAD_STATUS_LABELS,
    LEAD_STATUS_OPTIONS,
    PACKAGE_STATUS_LABELS,
    PACKAGE_STATUS_OPTIONS,
    can_manage_software_packages,
    create_software_package,
    get_package_by_id,
    get_software_lead_for_user,
    list_all_packages,
    list_software_leads,
    update_software_lead,
    update_software_package,
)


router = APIRouter(prefix="/admin", tags=["admin-software"])


def software_admin_context(current_user: User) -> dict:
    return {
        "current_user": current_user,
        "lead_status_options": LEAD_STATUS_OPTIONS,
        "lead_status_labels": LEAD_STATUS_LABELS,
        "lead_status_badges": LEAD_STATUS_BADGES,
        "package_status_options": PACKAGE_STATUS_OPTIONS,
        "package_status_labels": PACKAGE_STATUS_LABELS,
        "can_manage_packages": can_manage_software_packages(current_user),
    }


@router.get("/software-leads", response_class=HTMLResponse)
async def software_lead_list(
    request: Request,
    keyword: str = "",
    status_filter: str = "",
    package_filter: str = "",
    assigned_user_filter: str = "",
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    leads = list_software_leads(
        db,
        current_user,
        keyword=keyword,
        status=status_filter,
        package_id=package_filter,
        assigned_user_id=assigned_user_filter,
    )
    context = software_admin_context(current_user)
    context.update(
        {
            "page_title": "Lead phần mềm",
            "leads": leads,
            "packages": list_all_packages(db),
            "assignable_users": list_assignable_users(db),
            "filters": {
                "keyword": keyword,
                "status_filter": status_filter,
                "package_filter": package_filter,
                "assigned_user_filter": assigned_user_filter,
            },
        }
    )
    return templates.TemplateResponse(request, "admin/software_leads/list.html", context)


@router.get("/software-leads/{lead_id}", response_class=HTMLResponse)
async def software_lead_detail(
    request: Request,
    lead_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    lead = get_software_lead_for_user(db, lead_id, current_user)
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    context = software_admin_context(current_user)
    context.update(
        {
            "page_title": f"Lead phần mềm #{lead.id}",
            "lead": lead,
            "packages": list_all_packages(db),
            "assignable_users": list_assignable_users(db),
        }
    )
    return templates.TemplateResponse(request, "admin/software_leads/detail.html", context)


@router.post("/software-leads/{lead_id}/update")
async def software_lead_update(
    lead_id: int,
    status_value: str = Form("new"),
    assigned_user_id: str = Form(""),
    suggested_package_id: str = Form(""),
    ai_analysis: str = Form(""),
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    lead = get_software_lead_for_user(db, lead_id, current_user)
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    try:
        update_software_lead(
            db,
            lead,
            status=status_value,
            assigned_user_id=assigned_user_id,
            suggested_package_id=suggested_package_id,
            ai_analysis=ai_analysis,
        )
    except (SQLAlchemyError, ValueError):
        pass

    return RedirectResponse(
        url=f"/admin/software-leads/{lead_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/software-packages", response_class=HTMLResponse)
async def software_package_list(
    request: Request,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    context = software_admin_context(current_user)
    context.update(
        {
            "page_title": "Gói phần mềm",
            "packages": list_all_packages(db),
        }
    )
    return templates.TemplateResponse(request, "admin/software_packages/list.html", context)


def package_form_context(
    request: Request,
    current_user: User,
    *,
    form_data: dict | None = None,
    package=None,
    errors: list[str] | None = None,
    mode: str = "create",
):
    context = software_admin_context(current_user)
    context.update(
        {
            "request": request,
            "page_title": "Gói phần mềm",
            "form_data": form_data or {},
            "package": package,
            "errors": errors or [],
            "mode": mode,
        }
    )
    return context


@router.get("/software-packages/create", response_class=HTMLResponse)
async def software_package_create_form(
    request: Request,
    current_user: User = Depends(require_login),
):
    if not can_manage_software_packages(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    return templates.TemplateResponse(
        request,
        "admin/software_packages/form.html",
        package_form_context(request, current_user, mode="create"),
    )


@router.post("/software-packages/create", response_class=HTMLResponse)
async def software_package_create(
    request: Request,
    package_name: str = Form(""),
    package_code: str = Form(""),
    max_camera: str = Form("0"),
    max_scanner: str = Form("0"),
    license_days: str = Form("365"),
    base_price: str = Form("0"),
    setup_fee: str = Form("0"),
    maintenance_fee: str = Form("0"),
    description: str = Form(""),
    package_status: str = Form("active"),
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_software_packages(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)

    form_data = {
        "package_name": package_name,
        "package_code": package_code,
        "max_camera": max_camera,
        "max_scanner": max_scanner,
        "license_days": license_days,
        "base_price": base_price,
        "setup_fee": setup_fee,
        "maintenance_fee": maintenance_fee,
        "description": description,
        "status": package_status,
    }
    try:
        create_software_package(db, status=package_status, **{k: v for k, v in form_data.items() if k != "status"})
    except (SQLAlchemyError, ValueError) as exc:
        return templates.TemplateResponse(
            request,
            "admin/software_packages/form.html",
            package_form_context(
                request,
                current_user,
                form_data=form_data,
                errors=str(exc).splitlines(),
                mode="create",
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    return RedirectResponse(
        url="/admin/software-packages",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/software-packages/{package_id}/edit", response_class=HTMLResponse)
async def software_package_edit_form(
    request: Request,
    package_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_software_packages(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    package = get_package_by_id(db, package_id)
    if not package:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    form_data = {
        "package_name": package.package_name,
        "package_code": package.package_code,
        "max_camera": package.max_camera,
        "max_scanner": package.max_scanner,
        "license_days": package.license_days,
        "base_price": package.base_price,
        "setup_fee": package.setup_fee,
        "maintenance_fee": package.maintenance_fee,
        "description": package.description or "",
        "status": package.status,
    }
    return templates.TemplateResponse(
        request,
        "admin/software_packages/form.html",
        package_form_context(
            request,
            current_user,
            form_data=form_data,
            package=package,
            mode="edit",
        ),
    )


@router.post("/software-packages/{package_id}/edit", response_class=HTMLResponse)
async def software_package_edit(
    request: Request,
    package_id: int,
    package_name: str = Form(""),
    package_code: str = Form(""),
    max_camera: str = Form("0"),
    max_scanner: str = Form("0"),
    license_days: str = Form("365"),
    base_price: str = Form("0"),
    setup_fee: str = Form("0"),
    maintenance_fee: str = Form("0"),
    description: str = Form(""),
    package_status: str = Form("active"),
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    if not can_manage_software_packages(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    package = get_package_by_id(db, package_id)
    if not package:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    form_data = {
        "package_name": package_name,
        "package_code": package_code,
        "max_camera": max_camera,
        "max_scanner": max_scanner,
        "license_days": license_days,
        "base_price": base_price,
        "setup_fee": setup_fee,
        "maintenance_fee": maintenance_fee,
        "description": description,
        "status": package_status,
    }
    try:
        update_software_package(
            db,
            package,
            status=package_status,
            **{k: v for k, v in form_data.items() if k != "status"},
        )
    except (SQLAlchemyError, ValueError) as exc:
        return templates.TemplateResponse(
            request,
            "admin/software_packages/form.html",
            package_form_context(
                request,
                current_user,
                form_data=form_data,
                package=package,
                errors=str(exc).splitlines(),
                mode="edit",
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    return RedirectResponse(
        url="/admin/software-packages",
        status_code=status.HTTP_303_SEE_OTHER,
    )
