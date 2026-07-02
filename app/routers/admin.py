from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.auth import require_login
from app.core.database import get_db
from app.models.user import User
from app.routers.public import templates
from app.services.consultation_service import count_orders_by_status
from app.services.software_consulting_service import count_software_leads_by_status
from app.services.software_quote_service import count_quotes_by_status, sum_expected_revenue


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
    software_stats = [
        {
            "label": "Lead phần mềm mới",
            "value": count_software_leads_by_status(db, current_user, "new"),
        },
        {
            "label": "Lead đang tư vấn",
            "value": count_software_leads_by_status(db, current_user, "consulting"),
        },
        {
            "label": "Lead đã gửi báo giá",
            "value": count_software_leads_by_status(db, current_user, "quoted"),
        },
        {
            "label": "Lead đã chốt",
            "value": count_software_leads_by_status(db, current_user, "closed"),
        },
    ]
    quote_stats = [
        {
            "label": "Báo giá phần mềm chờ gửi",
            "value": count_quotes_by_status(db, current_user, "draft"),
        },
        {
            "label": "Báo giá phần mềm đã gửi",
            "value": count_quotes_by_status(db, current_user, "sent"),
        },
        {
            "label": "Báo giá phần mềm đã chấp nhận",
            "value": count_quotes_by_status(db, current_user, "accepted"),
        },
        {
            "label": "Tổng doanh thu dự kiến",
            "value": sum_expected_revenue(db, current_user),
            "is_money": True,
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
            "software_stats": software_stats,
            "quote_stats": quote_stats,
            "next_modules": next_modules,
        },
    )
