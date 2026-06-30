from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.auth import require_login
from app.core.database import get_db
from app.models.user import User
from app.routers.public import templates
from app.services.consultation_service import count_orders_by_status


router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    stats = [
        {
            "label": "Đơn tư vấn mới",
            "value": count_orders_by_status(db, current_user, "new"),
        },
        {
            "label": "Đơn đang tư vấn",
            "value": count_orders_by_status(db, current_user, "consulting"),
        },
        {
            "label": "Đơn đã gửi báo giá",
            "value": count_orders_by_status(db, current_user, "quoted"),
        },
        {
            "label": "Đơn đã chốt",
            "value": count_orders_by_status(db, current_user, "closed"),
        },
    ]
    next_modules = [
        "Quản lý sản phẩm",
        "AI review sản phẩm",
        "Báo giá và chốt đơn",
        "API cho OpenClaw",
    ]
    return templates.TemplateResponse(
        request,
        "admin/dashboard.html",
        {
            "page_title": "Quản trị",
            "current_user": current_user,
            "stats": stats,
            "next_modules": next_modules,
        },
    )
