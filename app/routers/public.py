from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.core.config import get_settings
from app.core.database import check_database_connection


router = APIRouter(tags=["public"])
templates = Jinja2Templates(
    directory=str(Path(__file__).resolve().parents[1] / "templates"),
)
settings = get_settings()


def format_vnd(value) -> str:
    try:
        amount = float(value or 0)
    except (TypeError, ValueError):
        amount = 0
    return f"{amount:,.0f}".replace(",", ".") + " VNĐ"


def format_public_price(value) -> str:
    try:
        amount = float(value or 0)
    except (TypeError, ValueError):
        amount = 0
    if amount <= 0:
        return "Liên hệ"
    return format_vnd(amount)


templates.env.filters["vnd"] = format_vnd
templates.env.filters["public_price"] = format_public_price


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    features = [
        "Quản lý đơn tư vấn từ khách hàng",
        "Tư vấn phần mềm ghi hình camera tự động",
        "Tạo báo giá, hỗ trợ chốt đơn",
        "AI viết bài review sản phẩm camera, mạng máy tính, máy tính văn phòng",
        "Chuẩn bị API cho OpenClaw",
    ]
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "page_title": "Trang chủ",
            "settings": settings,
            "features": features,
        },
    )


@router.get("/health", response_class=HTMLResponse)
async def health(request: Request):
    database_ok, database_error = check_database_connection()
    return templates.TemplateResponse(
        request,
        "health.html",
        {
            "page_title": "Health",
            "settings": settings,
            "server_status": "OK",
            "database_status": "OK" if database_ok else "Lỗi kết nối",
            "database_ok": database_ok,
            "database_error": database_error,
        },
    )
