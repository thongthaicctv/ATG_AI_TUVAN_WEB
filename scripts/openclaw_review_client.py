from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

TASK_TYPE = "openclaw_review_client_daily"
REQUEST_TIMEOUT = 30
SETTINGS: dict[str, Any] = {}


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


class OpenClawClientError(Exception):
    """Friendly error raised for expected client/API failures."""


def load_settings() -> dict[str, Any]:
    load_dotenv(PROJECT_ROOT / ".env")
    base_url = os.getenv("OPENCLAW_CLIENT_BASE_URL") or os.getenv("SITE_URL") or "http://127.0.0.1:8000"
    api_key = (os.getenv("OPENCLAW_API_KEY") or "").strip()
    try:
        daily_limit = int(os.getenv("OPENCLAW_CLIENT_DAILY_LIMIT", "3"))
    except ValueError:
        daily_limit = 3

    return {
        "base_url": base_url.rstrip("/"),
        "api_key": api_key,
        "daily_limit": max(daily_limit, 1),
        "category": (os.getenv("OPENCLAW_CLIENT_CATEGORY") or "").strip(),
        "brand": (os.getenv("OPENCLAW_CLIENT_BRAND") or "").strip(),
    }


def headers() -> dict[str, str]:
    api_key = SETTINGS.get("api_key", "")
    if not api_key:
        raise OpenClawClientError("Thiếu OPENCLAW_API_KEY trong file .env.")
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


def api_url(path: str) -> str:
    return f"{SETTINGS['base_url']}{path}"


def parse_response(response: requests.Response, path: str) -> dict[str, Any]:
    if response.status_code == 401:
        raise OpenClawClientError("API key sai hoặc chưa được cấu hình đúng.")
    try:
        data = response.json()
    except ValueError as exc:
        raise OpenClawClientError(f"API {path} không trả về JSON hợp lệ.") from exc
    if response.status_code >= 400 or data.get("success") is False:
        message = data.get("error") or data.get("message") or f"HTTP {response.status_code}"
        raise OpenClawClientError(f"API {path} lỗi: {message}")
    return data


def api_get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        response = requests.get(
            api_url(path),
            headers=headers(),
            params=params or {},
            timeout=REQUEST_TIMEOUT,
        )
    except requests.ConnectionError as exc:
        raise OpenClawClientError(
            "Không kết nối được server. Hãy chạy run_dev.bat trước khi chạy client."
        ) from exc
    except requests.RequestException as exc:
        raise OpenClawClientError(f"Lỗi khi gọi API {path}: {exc}") from exc
    return parse_response(response, path)


def api_post(path: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        response = requests.post(
            api_url(path),
            headers=headers(),
            json=data or {},
            timeout=REQUEST_TIMEOUT,
        )
    except requests.ConnectionError as exc:
        raise OpenClawClientError(
            "Không kết nối được server. Hãy chạy run_dev.bat trước khi chạy client."
        ) from exc
    except requests.RequestException as exc:
        raise OpenClawClientError(f"Lỗi khi gọi API {path}: {exc}") from exc
    return parse_response(response, path)


def check_health() -> dict[str, Any]:
    return api_get("/api/openclaw/health")


def get_pending_products(
    limit: int,
    category: str | None = None,
    brand: str | None = None,
) -> list[dict[str, Any]]:
    params: dict[str, Any] = {"limit": limit}
    if category:
        params["category"] = category
    if brand:
        params["brand"] = brand
    data = api_get("/api/openclaw/products/pending-review", params=params)
    return data.get("products", [])


def get_product_detail(product_id: int) -> dict[str, Any]:
    data = api_get(f"/api/openclaw/products/{product_id}")
    product = data.get("product")
    if not isinstance(product, dict):
        raise OpenClawClientError(f"Không đọc được chi tiết sản phẩm ID {product_id}.")
    return product


def generate_review_from_product(product_id: int) -> dict[str, Any]:
    return api_post(f"/api/openclaw/products/{product_id}/generate-review")


def create_article_draft(article_data: dict[str, Any]) -> dict[str, Any]:
    return api_post("/api/openclaw/articles/create-draft", data=article_data)


def send_task_report(
    status: str,
    message: str,
    input_data: dict[str, Any],
    output_data: dict[str, Any],
    error_message: str = "",
) -> dict[str, Any]:
    return api_post(
        "/api/openclaw/tasks/report",
        data={
            "task_type": TASK_TYPE,
            "status": status,
            "message": message,
            "input_data": input_data,
            "output_data": output_data,
            "error_message": error_message,
        },
    )


def run_workflow() -> int:
    input_data = {
        "limit": SETTINGS["daily_limit"],
        "category": SETTINGS["category"],
        "brand": SETTINGS["brand"],
    }
    created_articles: list[int] = []
    failed_products: list[int] = []
    failed_errors: list[dict[str, Any]] = []

    check_health()
    print("[OK] Health check thành công.")

    products = get_pending_products(
        SETTINGS["daily_limit"],
        category=SETTINGS["category"],
        brand=SETTINGS["brand"],
    )
    if not products:
        print("[INFO] Không có sản phẩm nào cần tạo bài review.")
        send_task_report(
            "completed",
            "Không có sản phẩm nào cần tạo bài review.",
            input_data,
            {"created_articles": [], "failed_products": []},
        )
        print("[OK] Đã gửi báo cáo task.")
        return 0

    print(f"[OK] Tìm thấy {len(products)} sản phẩm chưa có bài review.")
    for product in products:
        product_id = int(product["id"])
        try:
            result = generate_review_from_product(product_id)
            article_id = result.get("article", {}).get("id")
            if article_id:
                created_articles.append(int(article_id))
            print(f"[OK] Đã tạo bài nháp cho sản phẩm ID {product_id}.")
        except OpenClawClientError as exc:
            failed_products.append(product_id)
            failed_errors.append({"product_id": product_id, "error": str(exc)})
            print(f"[WARN] Sản phẩm ID {product_id} lỗi: {exc}")

    has_errors = bool(failed_products)
    output_data = {
        "created_articles": created_articles,
        "failed_products": failed_products,
        "failed_errors": failed_errors,
    }
    status = "failed" if has_errors else "completed"
    message = (
        "Có lỗi khi tạo bài review"
        if has_errors
        else f"Đã tạo {len(created_articles)} bài review nháp"
    )
    error_message = "; ".join(item["error"] for item in failed_errors) if has_errors else ""
    send_task_report(status, message, input_data, output_data, error_message=error_message)
    print("[OK] Đã gửi báo cáo task.")
    return 1 if has_errors else 0


def main() -> int:
    global SETTINGS
    SETTINGS = load_settings()
    print("OpenClaw Review Client - ATG")
    print(f"Base URL: {SETTINGS['base_url']}")
    try:
        return run_workflow()
    except OpenClawClientError as exc:
        print(f"[ERROR] {exc}")
        try:
            if SETTINGS.get("api_key"):
                send_task_report(
                    "failed",
                    "Có lỗi khi tạo bài review",
                    {
                        "limit": SETTINGS.get("daily_limit"),
                        "category": SETTINGS.get("category", ""),
                        "brand": SETTINGS.get("brand", ""),
                    },
                    {"created_articles": [], "failed_products": []},
                    error_message=str(exc),
                )
                print("[OK] Đã gửi báo cáo task lỗi.")
        except OpenClawClientError as report_error:
            print(f"[WARN] Không gửi được báo cáo task lỗi: {report_error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
