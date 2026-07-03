from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.auth import require_login
from app.core.database import get_db
from app.models.user import User
from app.routers.public import templates
from app.services.consultation_service import list_assignable_users
from app.services.software_consulting_service import list_all_packages
from app.services.software_deployment_service import (
    DEPLOYMENT_STATUS_BADGES,
    DEPLOYMENT_STATUS_LABELS,
    DEPLOYMENT_STATUS_OPTIONS,
    PAYMENT_STATUS_BADGES,
    PAYMENT_STATUS_LABELS,
    PAYMENT_STATUS_OPTIONS,
    can_manage_software_deployments,
    get_deployment_for_user,
    list_software_deployments,
    update_deployment_order,
)


router = APIRouter(prefix="/admin", tags=["admin-software-deployments"])


def deployment_admin_context(current_user: User) -> dict:
    return {
        "current_user": current_user,
        "deployment_status_options": DEPLOYMENT_STATUS_OPTIONS,
        "deployment_status_labels": DEPLOYMENT_STATUS_LABELS,
        "deployment_status_badges": DEPLOYMENT_STATUS_BADGES,
        "payment_status_options": PAYMENT_STATUS_OPTIONS,
        "payment_status_labels": PAYMENT_STATUS_LABELS,
        "payment_status_badges": PAYMENT_STATUS_BADGES,
        "can_manage_deployments": can_manage_software_deployments(current_user),
    }


def deployment_form_payload(form) -> dict[str, object]:
    return {
        "payment_status": form.get("payment_status", ""),
        "deployment_status": form.get("deployment_status", ""),
        "machine_id": form.get("machine_id", ""),
        "license_key": form.get("license_key", ""),
        "expire_date": form.get("expire_date", ""),
        "assigned_user_id": form.get("assigned_user_id", ""),
        "note": form.get("note", ""),
    }


@router.get("/software-deployments", response_class=HTMLResponse)
async def software_deployment_list(
    request: Request,
    keyword: str = "",
    payment_status_filter: str = "",
    deployment_status_filter: str = "",
    package_filter: str = "",
    assigned_user_filter: str = "",
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    deployments = list_software_deployments(
        db,
        current_user,
        keyword=keyword,
        payment_status=payment_status_filter,
        deployment_status=deployment_status_filter,
        package_id=package_filter,
        assigned_user_id=assigned_user_filter,
    )
    context = deployment_admin_context(current_user)
    context.update(
        {
            "page_title": "Triển khai phần mềm",
            "deployments": deployments,
            "packages": list_all_packages(db),
            "assignable_users": list_assignable_users(db),
            "filters": {
                "keyword": keyword,
                "payment_status_filter": payment_status_filter,
                "deployment_status_filter": deployment_status_filter,
                "package_filter": package_filter,
                "assigned_user_filter": assigned_user_filter,
            },
        }
    )
    return templates.TemplateResponse(request, "admin/software_deployments/list.html", context)


@router.get("/software-deployments/{deployment_id}", response_class=HTMLResponse)
async def software_deployment_detail(
    request: Request,
    deployment_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    deployment = get_deployment_for_user(db, deployment_id, current_user)
    if not deployment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    context = deployment_admin_context(current_user)
    context.update(
        {
            "page_title": f"Đơn triển khai #{deployment.id}",
            "deployment": deployment,
            "assignable_users": list_assignable_users(db),
            "today_date": date.today(),
            "errors": [],
        }
    )
    return templates.TemplateResponse(request, "admin/software_deployments/detail.html", context)


@router.post("/software-deployments/{deployment_id}/update", response_class=HTMLResponse)
async def software_deployment_update(
    request: Request,
    deployment_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    deployment = get_deployment_for_user(db, deployment_id, current_user)
    if not deployment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    form = await request.form()
    try:
        update_deployment_order(db, deployment, current_user, deployment_form_payload(form))
    except (SQLAlchemyError, ValueError) as exc:
        context = deployment_admin_context(current_user)
        context.update(
            {
                "page_title": f"Đơn triển khai #{deployment.id}",
                "deployment": deployment,
                "assignable_users": list_assignable_users(db),
                "today_date": date.today(),
                "errors": str(exc).splitlines(),
            }
        )
        return templates.TemplateResponse(
            request,
            "admin/software_deployments/detail.html",
            context,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    return RedirectResponse(
        url=f"/admin/software-deployments/{deployment_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
