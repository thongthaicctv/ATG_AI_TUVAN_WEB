from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.public import templates
from app.services.software_consulting_service import (
    BUSINESS_TYPE_OPTIONS,
    create_software_lead,
    list_active_packages,
)
from app.services.telegram_service import notify_new_consultation_order


router = APIRouter(tags=["software-public"])


def software_form_context(form_data: dict | None = None, errors: list[str] | None = None) -> dict:
    return {
        "page_title": "Tư vấn phần mềm ghi hình",
        "business_type_options": BUSINESS_TYPE_OPTIONS,
        "form_data": form_data or {},
        "errors": errors or [],
    }


@router.get("/phan-mem-ghi-hinh", response_class=HTMLResponse)
async def software_intro(request: Request, db: Session = Depends(get_db)):
    packages = list_active_packages(db)
    return templates.TemplateResponse(
        request,
        "software_intro.html",
        {
            "page_title": "ATG Smart Recorder",
            "packages": packages,
        },
    )


@router.get("/tuvan-phan-mem-ghi-hinh", response_class=HTMLResponse)
async def software_lead_form(request: Request):
    return templates.TemplateResponse(
        request,
        "software_lead_form.html",
        software_form_context(),
    )


@router.post("/tuvan-phan-mem-ghi-hinh", response_class=HTMLResponse)
async def software_lead_submit(
    request: Request,
    customer_name: str = Form(""),
    phone: str = Form(""),
    zalo: str = Form(""),
    email: str = Form(""),
    company_name: str = Form(""),
    province: str = Form(""),
    business_type: str = Form(""),
    camera_count: str = Form(""),
    scanner_count: str = Form(""),
    orders_per_day: str = Form(""),
    storage_days: str = Form(""),
    camera_brand: str = Form(""),
    need_web_index: bool = Form(False),
    need_excel_report: bool = Form(False),
    need_remote_access: bool = Form(False),
    need_mariadb: bool = Form(False),
    need_multi_user: bool = Form(False),
    current_problem: str = Form(""),
    db: Session = Depends(get_db),
):
    form_data = {
        "customer_name": customer_name,
        "phone": phone,
        "zalo": zalo,
        "email": email,
        "company_name": company_name,
        "province": province,
        "business_type": business_type,
        "camera_count": camera_count,
        "scanner_count": scanner_count,
        "orders_per_day": orders_per_day,
        "storage_days": storage_days,
        "camera_brand": camera_brand,
        "need_web_index": need_web_index,
        "need_excel_report": need_excel_report,
        "need_remote_access": need_remote_access,
        "need_mariadb": need_mariadb,
        "need_multi_user": need_multi_user,
        "current_problem": current_problem,
    }

    try:
        lead = create_software_lead(db, form_data)
        if lead.consultation_order:
            notify_new_consultation_order(lead.consultation_order)
    except ValueError as exc:
        return templates.TemplateResponse(
            request,
            "software_lead_form.html",
            software_form_context(form_data, str(exc).splitlines()),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except SQLAlchemyError:
        return templates.TemplateResponse(
            request,
            "software_lead_form.html",
            software_form_context(
                form_data,
                ["Hệ thống chưa thể lưu yêu cầu tư vấn phần mềm. Vui lòng thử lại sau."],
            ),
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return templates.TemplateResponse(
        request,
        "software_lead_success.html",
        {
            "page_title": "Đã tiếp nhận tư vấn phần mềm",
            "lead": lead,
        },
    )
