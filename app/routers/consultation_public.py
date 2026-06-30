from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.public import templates
from app.services.consultation_service import (
    TOPIC_CHOICES,
    create_consultation_order,
    validate_consultation_form,
)
from app.services.telegram_service import notify_new_consultation_order


router = APIRouter(tags=["consultations-public"])


@router.get("/tuvan", response_class=HTMLResponse)
async def consultation_form(request: Request):
    return templates.TemplateResponse(
        request,
        "consultation_form.html",
        {
            "page_title": "Nhận tư vấn",
            "topic_choices": TOPIC_CHOICES,
            "form_data": {},
        },
    )


@router.post("/tuvan", response_class=HTMLResponse)
async def consultation_submit(
    request: Request,
    customer_name: str = Form(""),
    phone: str = Form(""),
    zalo: str = Form(""),
    email: str = Form(""),
    province: str = Form(""),
    topic: str = Form(""),
    content: str = Form(""),
    db: Session = Depends(get_db),
):
    form_data = {
        "customer_name": customer_name,
        "phone": phone,
        "zalo": zalo,
        "email": email,
        "province": province,
        "topic": topic,
        "content": content,
    }
    errors = validate_consultation_form(customer_name, phone, topic, content)

    if errors:
        return templates.TemplateResponse(
            request,
            "consultation_form.html",
            {
                "page_title": "Nhận tư vấn",
                "topic_choices": TOPIC_CHOICES,
                "form_data": form_data,
                "errors": errors,
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    try:
        order = create_consultation_order(
            db,
            customer_name=customer_name,
            phone=phone,
            zalo=zalo,
            email=email,
            province=province,
            topic=topic,
            content=content,
        )
        notify_new_consultation_order(order)
    except SQLAlchemyError:
        return templates.TemplateResponse(
            request,
            "consultation_form.html",
            {
                "page_title": "Nhận tư vấn",
                "topic_choices": TOPIC_CHOICES,
                "form_data": form_data,
                "errors": [
                    "Hệ thống chưa thể lưu yêu cầu tư vấn. Vui lòng thử lại sau."
                ],
            },
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return templates.TemplateResponse(
        request,
        "consultation_success.html",
        {
            "page_title": "Đã tiếp nhận tư vấn",
            "order": order,
        },
    )

