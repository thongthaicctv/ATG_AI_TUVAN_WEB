import json
from datetime import date

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.auth import require_login
from app.core.database import get_db
from app.models.user import User
from app.routers.public import templates
from app.services.review_service import (
    AI_TASK_STATUS_BADGES,
    AI_TASK_STATUS_LABELS,
    AI_TASK_STATUS_OPTIONS,
    get_ai_task,
    list_ai_task_types,
    list_ai_tasks,
)


router = APIRouter(prefix="/admin", tags=["admin-ai-tasks"])


def parse_date_filter(value: str) -> date | None:
    clean_value = (value or "").strip()
    if not clean_value:
        return None
    try:
        return date.fromisoformat(clean_value)
    except ValueError:
        return None


def pretty_json_text(value: str | None) -> str:
    if not value:
        return "-"
    try:
        parsed = json.loads(value)
    except (TypeError, ValueError):
        return value
    return json.dumps(parsed, ensure_ascii=False, indent=2)


def task_not_found_response(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "base.html",
        {
            "page_title": "Không tìm thấy AI task",
            "error_status": 404,
            "error_message": "AI task không tồn tại hoặc đã bị xóa.",
        },
        status_code=status.HTTP_404_NOT_FOUND,
    )


@router.get("/ai-tasks", response_class=HTMLResponse)
async def ai_task_list(
    request: Request,
    task_type: str = "",
    status_filter: str = "",
    created_from: str = "",
    created_to: str = "",
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    created_from_date = parse_date_filter(created_from)
    created_to_date = parse_date_filter(created_to)
    tasks = list_ai_tasks(
        db,
        task_type=task_type,
        status=status_filter,
        created_from=created_from_date,
        created_to=created_to_date,
    )
    return templates.TemplateResponse(
        request,
        "admin/ai_tasks/list.html",
        {
            "page_title": "AI Tasks",
            "current_user": current_user,
            "tasks": tasks,
            "task_types": list_ai_task_types(db),
            "task_status_options": AI_TASK_STATUS_OPTIONS,
            "task_status_labels": AI_TASK_STATUS_LABELS,
            "task_status_badges": AI_TASK_STATUS_BADGES,
            "filters": {
                "task_type": task_type.strip(),
                "status_filter": status_filter,
                "created_from": created_from,
                "created_to": created_to,
            },
        },
    )


@router.get("/ai-tasks/{task_id}", response_class=HTMLResponse)
async def ai_task_detail(
    request: Request,
    task_id: int,
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    task = get_ai_task(db, task_id)
    if not task:
        return task_not_found_response(request)

    return templates.TemplateResponse(
        request,
        "admin/ai_tasks/detail.html",
        {
            "page_title": f"AI Task #{task.id}",
            "current_user": current_user,
            "task": task,
            "task_status_labels": AI_TASK_STATUS_LABELS,
            "task_status_badges": AI_TASK_STATUS_BADGES,
            "input_data_pretty": pretty_json_text(task.input_data),
            "output_data_pretty": pretty_json_text(task.output_data),
        },
    )
