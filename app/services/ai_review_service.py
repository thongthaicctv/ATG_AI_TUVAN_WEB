from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from app.core.config import get_settings
from app.models.product import Product
from app.services.ai_provider_service import AIProviderService
from app.services.review_content_builder import build_review_payload, product_to_dict


AI_REVIEW_SYSTEM_PROMPT = """
Bạn là chuyên gia tư vấn thiết bị camera, mạng máy tính, WiFi, NAS và máy tính văn phòng cho ATG Solution.
Nhiệm vụ của bạn là viết bài review sản phẩm bằng tiếng Việt, theo phong cách tư vấn kỹ thuật dễ hiểu, trung thực và hữu ích cho khách hàng.

Quy tắc bắt buộc:
- Không phóng đại.
- Không tạo đánh giá giả của khách hàng.
- Không tự bịa thông số kỹ thuật.
- Không báo giá chính thức nếu dữ liệu giá không có.
- Không cam kết tương thích 100% nếu chưa khảo sát thực tế.
- Nếu thiếu thông số, hãy ghi rõ cần kiểm tra thêm từ tài liệu hãng hoặc nhà cung cấp.
- Bài viết phải có tính tư vấn thực tế.
- Kết bài phải mời khách để lại số điện thoại hoặc liên hệ kỹ thuật ATG để được tư vấn cấu hình phù hợp.

Chỉ trả về JSON thuần, không bọc trong markdown/code fence, theo schema:
{
  "title": "...",
  "summary": "...",
  "content": "...",
  "seo_title": "...",
  "seo_description": "...",
  "keywords": "..."
}
""".strip()


REQUIRED_MARKDOWN_SECTIONS = [
    "## 1. Tổng quan sản phẩm",
    "## 2. Sản phẩm này phù hợp với nhu cầu nào?",
    "## 3. Thông số kỹ thuật đáng chú ý",
    "## 4. Ưu điểm khi triển khai thực tế",
    "## 5. Hạn chế và điểm cần kiểm tra trước khi mua",
    "## 6. Gợi ý cấu hình/lắp đặt",
    "## 7. Có nên chọn sản phẩm này không?",
    "## 8. Kết luận và tư vấn",
]


@dataclass(frozen=True)
class ReviewGenerationResult:
    payload: dict[str, str]
    mode: str
    provider: str
    model: str
    raw_output: str | None = None
    used_json_fallback: bool = False


def _text(value: Any) -> str:
    return str(value or "").strip()


def _product_prompt_data(product: Product) -> dict[str, str]:
    data = product_to_dict(product)
    return {
        "name": _text(data.get("name")),
        "brand": _text(data.get("brand")),
        "model": _text(data.get("model")),
        "category": _text(data.get("category")),
        "short_description": _text(data.get("short_description")),
        "specs": _text(data.get("specs")),
        "advantages": _text(data.get("advantages")),
        "disadvantages": _text(data.get("disadvantages")),
        "target_user": _text(data.get("target_user")),
        "price": _text(data.get("price")),
        "source_url": _text(data.get("source_url")),
    }


def build_ai_review_user_prompt(product: Product) -> str:
    settings = get_settings()
    product_data = _product_prompt_data(product)
    sections = "\n".join(f"- {section}" for section in REQUIRED_MARKDOWN_SECTIONS)
    return f"""
Hãy viết bài review sản phẩm sau:

{json.dumps(product_data, ensure_ascii=False, indent=2)}

Yêu cầu bài viết:
- Viết bằng tiếng Việt.
- Tối thiểu khoảng {settings.ai_review_min_words} từ nếu dữ liệu đủ.
- Dùng Markdown trong trường "content".
- Không bịa thông số.
- Không tạo review giả.
- Không báo giá chính thức.
- Có CTA cuối bài.
- Content phải có đúng các mục chính sau:
{sections}

Yêu cầu output:
- Trả về JSON thuần, không có chữ giải thích bên ngoài.
- Không dùng markdown code fence quanh JSON.
- Các key bắt buộc: title, summary, content, seo_title, seo_description, keywords.
""".strip()


def _strip_json_fence(text: str) -> str:
    clean_text = text.strip()
    fenced_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", clean_text, flags=re.DOTALL | re.IGNORECASE)
    if fenced_match:
        return fenced_match.group(1).strip()
    return clean_text


def _parse_ai_json(raw_text: str) -> dict[str, str] | None:
    clean_text = _strip_json_fence(raw_text)
    try:
        parsed = json.loads(clean_text)
    except ValueError:
        return None
    if not isinstance(parsed, dict):
        return None
    payload: dict[str, str] = {}
    for key in ("title", "summary", "content", "seo_title", "seo_description", "keywords"):
        payload[key] = _text(parsed.get(key))
    if not payload["title"] or not payload["content"]:
        return None
    return payload


def _fallback_payload_from_ai_text(product: Product, raw_text: str) -> dict[str, str]:
    mock_payload = build_review_payload(product, include_product_id=False)
    name = _text(getattr(product, "name", "")) or "sản phẩm"
    title = f"Review {name}"
    summary = f"Bài review {name} được tạo bằng AI và cần admin kiểm duyệt trước khi đăng."
    return {
        "title": title,
        "summary": summary,
        "content": raw_text.strip(),
        "seo_title": title[:255],
        "seo_description": summary[:160],
        "keywords": _text(mock_payload.get("keywords")),
    }


def _normalize_payload(payload: dict[str, Any]) -> dict[str, str]:
    return {
        "title": _text(payload.get("title")),
        "summary": _text(payload.get("summary")),
        "content": _text(payload.get("content")),
        "seo_title": _text(payload.get("seo_title")),
        "seo_description": _text(payload.get("seo_description")),
        "keywords": _text(payload.get("keywords")),
    }


def generate_product_review_result(product: Product) -> ReviewGenerationResult:
    settings = get_settings()
    provider = (settings.ai_provider or "openai").strip() or "openai"
    model = (settings.ai_model or "gpt-4o-mini").strip() or "gpt-4o-mini"

    if not settings.ai_enable:
        payload = _normalize_payload(build_review_payload(product, include_product_id=False))
        return ReviewGenerationResult(
            payload=payload,
            mode="mock",
            provider="mock",
            model="template",
        )

    raw_output = AIProviderService().generate_text(
        AI_REVIEW_SYSTEM_PROMPT,
        build_ai_review_user_prompt(product),
    )
    parsed_payload = _parse_ai_json(raw_output)
    if parsed_payload:
        return ReviewGenerationResult(
            payload=parsed_payload,
            mode="ai",
            provider=provider,
            model=model,
            raw_output=raw_output,
        )

    return ReviewGenerationResult(
        payload=_fallback_payload_from_ai_text(product, raw_output),
        mode="ai",
        provider=provider,
        model=model,
        raw_output=raw_output,
        used_json_fallback=True,
    )


def generate_product_review(product: Product) -> dict[str, str]:
    return generate_product_review_result(product).payload
