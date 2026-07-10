from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import get_settings
from app.routers import (
    admin,
    admin_ai_tasks,
    admin_consultations,
    admin_products,
    admin_reviews,
    admin_software,
    admin_software_deployments,
    admin_software_quotes,
    auth,
    consultation_public,
    openclaw_api,
    product_public,
    public,
    review_public,
    software_public,
    software_quote_public,
)
from app.services.software_consulting_service import ensure_software_catalog_on_startup
from app.services.user_service import ensure_default_admin_on_startup


settings = get_settings()
BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title=settings.app_name,
    debug=settings.app_debug,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.secret_key,
    same_site="lax",
    https_only=False,
)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static",
)

app.include_router(public.router)
app.include_router(product_public.router)
app.include_router(review_public.router)
app.include_router(consultation_public.router)
app.include_router(software_public.router)
app.include_router(software_quote_public.router)
app.include_router(openclaw_api.router)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(admin_ai_tasks.router)
app.include_router(admin_consultations.router)
app.include_router(admin_products.router)
app.include_router(admin_reviews.router)
app.include_router(admin_software.router)
app.include_router(admin_software_deployments.router)
app.include_router(admin_software_quotes.router)


@app.on_event("startup")
async def startup_event() -> None:
    ensure_default_admin_on_startup()
    ensure_software_catalog_on_startup()


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> HTMLResponse:
    headers = getattr(exc, "headers", None) or {}
    if 300 <= exc.status_code < 400 and "Location" in headers:
        return RedirectResponse(
            url=headers["Location"],
            status_code=exc.status_code,
        )

    if exc.status_code == 404:
        return public.templates.TemplateResponse(
            request,
            "base.html",
            {
                "page_title": "Không tìm thấy trang",
                "error_status": 404,
                "error_message": "Trang bạn yêu cầu hiện chưa được xây dựng.",
            },
            status_code=404,
        )

    return HTMLResponse(
        content=f"<h1>{exc.status_code}</h1><p>{exc.detail}</p>",
        status_code=exc.status_code,
        headers=headers,
    )
