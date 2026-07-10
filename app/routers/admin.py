from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.auth import require_login
from app.core.database import get_db
from app.models.user import User
from app.routers.public import templates
from app.services.consultation_service import count_orders_by_status
from app.services.ai_provider_service import get_ai_mode_info
from app.services.product_service import count_products
from app.services.review_service import (
    count_ai_tasks,
    count_ai_tasks_today,
    count_products_without_review,
    count_reviews,
)
from app.services.software_consulting_service import count_software_leads_by_status
from app.services.software_deployment_service import (
    count_deployments_by_status,
    count_license_expiring_soon,
)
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
    deployment_stats = [
        {
            "label": "Đơn triển khai chờ thanh toán",
            "value": count_deployments_by_status(db, current_user, "waiting_payment"),
        },
        {
            "label": "Đơn triển khai chờ cài đặt",
            "value": count_deployments_by_status(db, current_user, "waiting_install"),
        },
        {
            "label": "Đơn đang cài đặt",
            "value": count_deployments_by_status(db, current_user, "installing"),
        },
        {
            "label": "Đơn đã triển khai",
            "value": count_deployments_by_status(db, current_user, "deployed"),
        },
        {
            "label": "License sắp hết hạn 30 ngày",
            "value": count_license_expiring_soon(db, current_user, 30),
        },
    ]
    product_stats = [
        {
            "label": "Tổng sản phẩm",
            "value": count_products(db),
        },
        {
            "label": "Sản phẩm đang bán",
            "value": count_products(db, status="active"),
        },
        {
            "label": "Sản phẩm tạm ẩn",
            "value": count_products(db, status="inactive"),
        },
        {
            "label": "Sản phẩm chưa có bài review",
            "value": count_products_without_review(db),
            "note": "Tính theo sản phẩm đang bán chưa từng có bài review.",
        },
    ]
    review_stats = [
        {
            "label": "Tổng bài review",
            "value": count_reviews(db),
        },
        {
            "label": "Bài chờ duyệt",
            "value": count_reviews(db, status="pending_review"),
        },
        {
            "label": "Bài đã đăng",
            "value": count_reviews(db, status="published"),
        },
        {
            "label": "Bài cần sửa",
            "value": count_reviews(db, status="need_edit"),
        },
    ]
    workflow_stats = [
        {
            "label": "AI task hôm nay",
            "value": count_ai_tasks_today(db),
        },
        {
            "label": "AI task hoàn thành",
            "value": count_ai_tasks(db, status="completed"),
        },
        {
            "label": "AI task lỗi",
            "value": count_ai_tasks(db, status="failed"),
        },
        {
            "label": "Bài review chờ duyệt",
            "value": count_reviews(db, status="pending_review"),
        },
    ]
    next_modules = [
        "OpenClaw/API tự động tạo bài review",
        "Theo dõi gia hạn license",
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
            "deployment_stats": deployment_stats,
            "product_stats": product_stats,
            "review_stats": review_stats,
            "workflow_stats": workflow_stats,
            "ai_mode": get_ai_mode_info(),
            "next_modules": next_modules,
        },
    )
