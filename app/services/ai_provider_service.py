from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.config import get_settings


class AIProviderError(Exception):
    """Friendly error raised when a real AI provider cannot generate text."""


class AIProviderConfigurationError(AIProviderError):
    """Raised when AI is enabled but provider settings are incomplete."""


@dataclass(frozen=True)
class AIModeInfo:
    mode: str
    enabled: bool
    provider: str
    model: str
    timeout_seconds: int
    max_output_tokens: int
    temperature: float
    min_words: int
    language: str


def get_ai_mode_info() -> AIModeInfo:
    settings = get_settings()
    provider = (settings.ai_provider or "openai").strip() or "openai"
    model = (settings.ai_model or "gpt-4o-mini").strip() or "gpt-4o-mini"
    return AIModeInfo(
        mode="Real API" if settings.ai_enable else "Mock",
        enabled=settings.ai_enable,
        provider=provider,
        model=model,
        timeout_seconds=settings.ai_timeout_seconds,
        max_output_tokens=settings.ai_max_output_tokens,
        temperature=settings.ai_temperature,
        min_words=settings.ai_review_min_words,
        language=settings.ai_review_language or "vi",
    )


def _extract_output_text(response: Any) -> str:
    output_text = str(getattr(response, "output_text", "") or "").strip()
    if output_text:
        return output_text

    collected: list[str] = []
    for item in getattr(response, "output", []) or []:
        for content in getattr(item, "content", []) or []:
            text = getattr(content, "text", None)
            if text:
                collected.append(str(text))
    return "\n".join(collected).strip()


def _safe_error_message(exc: Exception, api_key: str) -> str:
    message = str(exc).strip() or exc.__class__.__name__
    if api_key:
        message = message.replace(api_key, "[hidden_api_key]")
    return message


class AIProviderService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        if not self.settings.ai_enable:
            raise AIProviderConfigurationError("AI thật đang tắt. Hệ thống đang dùng mock/template.")

        provider = (self.settings.ai_provider or "openai").strip().lower()
        if provider != "openai":
            raise AIProviderConfigurationError(f"AI_PROVIDER={provider} chưa được hỗ trợ trong phase này.")

        api_key = (self.settings.ai_api_key or "").strip()
        if not api_key:
            raise AIProviderConfigurationError("Chưa cấu hình AI_API_KEY.")

        return self._generate_openai_text(system_prompt, user_prompt, api_key)

    def _generate_openai_text(self, system_prompt: str, user_prompt: str, api_key: str) -> str:
        try:
            from openai import OpenAI
        except ModuleNotFoundError as exc:
            raise AIProviderConfigurationError(
                "Chưa cài package openai. Hãy chạy pip install -r requirements.txt."
            ) from exc

        client = OpenAI(
            api_key=api_key,
            timeout=max(self.settings.ai_timeout_seconds, 1),
        )
        model = (self.settings.ai_model or "gpt-4o-mini").strip() or "gpt-4o-mini"

        try:
            response = client.responses.create(
                model=model,
                instructions=system_prompt,
                input=user_prompt,
                max_output_tokens=max(self.settings.ai_max_output_tokens, 500),
                temperature=self.settings.ai_temperature,
            )
        except Exception as exc:
            raise AIProviderError(f"Lỗi khi gọi OpenAI API: {_safe_error_message(exc, api_key)}") from exc

        text = _extract_output_text(response)
        if not text:
            raise AIProviderError("AI API không trả về nội dung.")
        return text
