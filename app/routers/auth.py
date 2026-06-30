from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_login
from app.core.database import get_db
from app.core.security import verify_password
from app.models.user import User
from app.routers.public import templates
from app.services.user_service import (
    authenticate_user,
    change_user_password,
    get_user_by_username,
)


router = APIRouter(tags=["auth"])


@router.get("/login", response_class=HTMLResponse)
async def login_page(
    request: Request,
    current_user: User | None = Depends(get_current_user),
):
    if current_user:
        return RedirectResponse(url="/admin", status_code=status.HTTP_303_SEE_OTHER)

    return templates.TemplateResponse(
        request,
        "login.html",
        {
            "page_title": "Đăng nhập",
        },
    )


@router.post("/login", response_class=HTMLResponse)
async def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    error = None

    try:
        user = get_user_by_username(db, username)
        if user and not user.is_active:
            error = "Tài khoản đã bị khóa hoặc ngừng hoạt động."
        elif not authenticate_user(db, username, password):
            error = "Sai tài khoản hoặc mật khẩu."
        else:
            request.session.clear()
            request.session["user_id"] = user.id
            return RedirectResponse(
                url="/admin",
                status_code=status.HTTP_303_SEE_OTHER,
            )
    except SQLAlchemyError:
        error = "Không thể kết nối database. Vui lòng kiểm tra cấu hình MariaDB."

    return templates.TemplateResponse(
        request,
        "login.html",
        {
            "page_title": "Đăng nhập",
            "error": error,
            "username": username,
        },
        status_code=status.HTTP_400_BAD_REQUEST,
    )


@router.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/change-password", response_class=HTMLResponse)
async def change_password_page(
    request: Request,
    current_user: User = Depends(require_login),
):
    return templates.TemplateResponse(
        request,
        "change_password.html",
        {
            "page_title": "Đổi mật khẩu",
            "current_user": current_user,
        },
    )


@router.post("/change-password", response_class=HTMLResponse)
async def change_password_submit(
    request: Request,
    current_password: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    current_user: User = Depends(require_login),
    db: Session = Depends(get_db),
):
    error = None
    success = None

    if not verify_password(current_password, current_user.password_hash):
        error = "Mật khẩu hiện tại không đúng."
    elif len(new_password) < 6:
        error = "Mật khẩu mới cần có ít nhất 6 ký tự."
    elif new_password != confirm_password:
        error = "Xác nhận mật khẩu mới không khớp."
    else:
        try:
            current_user = change_user_password(db, current_user, new_password)
            success = "Đổi mật khẩu thành công."
        except ValueError as exc:
            error = str(exc)
        except SQLAlchemyError:
            error = "Không thể cập nhật mật khẩu. Vui lòng thử lại."

    return templates.TemplateResponse(
        request,
        "change_password.html",
        {
            "page_title": "Đổi mật khẩu",
            "current_user": current_user,
            "error": error,
            "success": success,
        },
        status_code=status.HTTP_400_BAD_REQUEST if error else status.HTTP_200_OK,
    )

