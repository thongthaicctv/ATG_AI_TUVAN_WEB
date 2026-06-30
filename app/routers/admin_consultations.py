from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.auth import require_login
from app.core.database import get_db
from app.models.user import User
from app.routers.public import templates
from app.services.consultation_service import (
    PRIORITY_BADGES,
    PRIORITY_LABELS,
    PRIORITY_OPTIONS,
    STATUS_BADGES,
    STATUS_LABELS,
    STATUS_OPTIONS,
    add_order_note,
    get_consultation_order_for_user,
    list_assignable_users,
    list_consultation_orders,
    update_consultation_order,
)


router = APIRouter(prefix="/admin/consultations", tags=["admin-consultations"])


def template_context(current_user: User) -> dict:
    return {
        "current_user": current_user,
        "status_options": STATUS_OPTIONS,
        "priority_options": PRIORITY_OPTIONS,
        "status_labels": STATUS_LABELS,
        "priority_labels": PRIORITY_LABELS,
        "status_badges": STATUS_BADGES,
        "priority_badges": PRIORITY_BADGES,
    }


@router.get("", response_class=HTMLResponse)
async def consultation_list(
    request: Request,
    keyword: str = "",
    status_filter: str = "",
    priority_filter: str = "",
    source_filter: str = "",
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    orders = list_consultation_orders(
        db,
        current_user,
        keyword=keyword,
        status=status_filter,
        priority=priority_filter,
        source=source_filter,
    )
    context = template_context(current_user)
    context.update(
        {
            "page_title": "Đơn tư vấn",
            "orders": orders,
            "filters": {
                "keyword": keyword,
                "status_filter": status_filter,
                "priority_filter": priority_filter,
                "source_filter": source_filter,
            },
        }
    )
    return templates.TemplateResponse(request, "admin/consultations/list.html", context)


@router.get("/{order_id}", response_class=HTMLResponse)
async def consultation_detail(
    request: Request,
    order_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    order = get_consultation_order_for_user(db, order_id, current_user)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    context = template_context(current_user)
    context.update(
        {
            "page_title": f"Đơn {order.order_code}",
            "order": order,
            "assignable_users": list_assignable_users(db),
        }
    )
    return templates.TemplateResponse(request, "admin/consultations/detail.html", context)


@router.post("/{order_id}/update")
async def consultation_update(
    order_id: int,
    status_value: str = Form("new"),
    priority: str = Form("normal"),
    assigned_user_id: str = Form(""),
    ai_summary: str = Form(""),
    ai_answer: str = Form(""),
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    order = get_consultation_order_for_user(db, order_id, current_user)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    try:
        update_consultation_order(
            db,
            order,
            current_user,
            status=status_value,
            priority=priority,
            assigned_user_id=assigned_user_id,
            ai_summary=ai_summary,
            ai_answer=ai_answer,
        )
    except (SQLAlchemyError, ValueError):
        pass

    return RedirectResponse(
        url=f"/admin/consultations/{order_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/{order_id}/notes")
async def consultation_add_note(
    order_id: int,
    note: str = Form(""),
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    order = get_consultation_order_for_user(db, order_id, current_user)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    try:
        add_order_note(db, order, current_user, note)
    except (SQLAlchemyError, ValueError):
        pass

    return RedirectResponse(
        url=f"/admin/consultations/{order_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )

