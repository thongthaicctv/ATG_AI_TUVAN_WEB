from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.public import templates
from app.services.software_quote_service import (
    QUOTE_STATUS_BADGES,
    QUOTE_STATUS_LABELS,
    accept_public_quote,
    can_customer_accept_quote,
    get_public_quote_by_code_and_token,
)
from app.services.telegram_service import notify_public_quote_accepted


router = APIRouter(tags=["software-quote-public"])


def public_quote_context(quote, token: str, errors: list[str] | None = None) -> dict:
    return {
        "page_title": f"Báo giá {quote.quote_code}",
        "quote": quote,
        "quote_token": token,
        "errors": errors or [],
        "can_accept": can_customer_accept_quote(quote),
        "quote_status_labels": QUOTE_STATUS_LABELS,
        "quote_status_badges": QUOTE_STATUS_BADGES,
    }


def invalid_quote_response(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "public_quote_invalid.html",
        {
            "page_title": "Báo giá không hợp lệ",
        },
        status_code=status.HTTP_404_NOT_FOUND,
    )


@router.get("/q/{quote_code}", response_class=HTMLResponse)
async def public_quote_view(
    request: Request,
    quote_code: str,
    token: str = "",
    db: Session = Depends(get_db),
):
    quote = get_public_quote_by_code_and_token(db, quote_code, token)
    if not quote:
        return invalid_quote_response(request)

    return templates.TemplateResponse(
        request,
        "public_quote.html",
        public_quote_context(quote, token),
    )


@router.post("/q/{quote_code}/accept", response_class=HTMLResponse)
async def public_quote_accept(
    request: Request,
    quote_code: str,
    token: str = Form(""),
    customer_confirm_name: str = Form(""),
    customer_confirm_phone: str = Form(""),
    agree_checkbox: str | None = Form(None),
    db: Session = Depends(get_db),
):
    quote = get_public_quote_by_code_and_token(db, quote_code, token)
    if not quote:
        return invalid_quote_response(request)

    errors = []
    if not customer_confirm_name.strip():
        errors.append("Vui lòng nhập họ tên người xác nhận.")
    if not customer_confirm_phone.strip():
        errors.append("Vui lòng nhập số điện thoại xác nhận.")
    if not agree_checkbox:
        errors.append("Vui lòng tick xác nhận đồng ý báo giá.")
    if not can_customer_accept_quote(quote):
        errors.append("Báo giá này hiện không thể xác nhận.")

    if errors:
        return templates.TemplateResponse(
            request,
            "public_quote.html",
            public_quote_context(quote, token, errors),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    try:
        quote = accept_public_quote(
            db,
            quote,
            customer_ip=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        notify_public_quote_accepted(quote)
    except (SQLAlchemyError, ValueError):
        return templates.TemplateResponse(
            request,
            "public_quote.html",
            public_quote_context(
                quote,
                token,
                ["Hệ thống chưa thể ghi nhận xác nhận. Vui lòng thử lại sau."],
            ),
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return templates.TemplateResponse(
        request,
        "public_quote_accepted.html",
        {
            "page_title": "Đã xác nhận báo giá",
            "quote": quote,
            "quote_status_labels": QUOTE_STATUS_LABELS,
        },
    )
