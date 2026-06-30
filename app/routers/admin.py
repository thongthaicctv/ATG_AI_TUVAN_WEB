from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.routers.public import templates


router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("", response_class=HTMLResponse)
async def dashboard(request: Request):
    stats = [
        {"label": "Đơn tư vấn mới", "value": "0"},
        {"label": "Báo giá chờ xử lý", "value": "0"},
        {"label": "Bài review AI", "value": "0"},
    ]
    next_modules = [
        "Đăng nhập admin",
        "Kết nối database SQLAlchemy",
        "Quản lý sản phẩm",
        "Quản lý đơn tư vấn và báo giá",
    ]
    return templates.TemplateResponse(
        request,
        "admin/dashboard.html",
        {
            "page_title": "Quản trị",
            "stats": stats,
            "next_modules": next_modules,
        },
    )
