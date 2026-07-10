import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


def _get_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _get_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return float(value)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "ATG AI TUVAN WEB")
    app_env: str = os.getenv("APP_ENV", "development")
    app_debug: bool = _get_bool("APP_DEBUG", True)
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))
    site_url: str = os.getenv("SITE_URL", "http://127.0.0.1:8000")
    database_url: str = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://atg_tuvan_app:YOUR_PASSWORD@localhost:3306/atg_ai_tuvan_web",
    )
    secret_key: str = os.getenv("SECRET_KEY", "change_this_secret_key")
    openclaw_api_key: str = os.getenv("OPENCLAW_API_KEY", "")
    openclaw_allow_auto_publish: bool = _get_bool(
        "OPENCLAW_ALLOW_AUTO_PUBLISH",
        False,
    )
    openclaw_max_products_per_request: int = int(
        os.getenv("OPENCLAW_MAX_PRODUCTS_PER_REQUEST", "5")
    )
    openclaw_client_base_url: str = os.getenv("OPENCLAW_CLIENT_BASE_URL", "http://127.0.0.1:8000")
    openclaw_client_daily_limit: int = int(os.getenv("OPENCLAW_CLIENT_DAILY_LIMIT", "3"))
    openclaw_client_category: str = os.getenv("OPENCLAW_CLIENT_CATEGORY", "")
    openclaw_client_brand: str = os.getenv("OPENCLAW_CLIENT_BRAND", "")
    ai_enable: bool = _get_bool("AI_ENABLE", False)
    ai_provider: str = os.getenv("AI_PROVIDER", "openai")
    ai_api_key: str = os.getenv("AI_API_KEY", "")
    ai_model: str = os.getenv("AI_MODEL", "gpt-4o-mini")
    ai_timeout_seconds: int = _get_int("AI_TIMEOUT_SECONDS", 60)
    ai_max_output_tokens: int = _get_int("AI_MAX_OUTPUT_TOKENS", 3000)
    ai_temperature: float = _get_float("AI_TEMPERATURE", 0.4)
    ai_review_min_words: int = _get_int("AI_REVIEW_MIN_WORDS", 800)
    ai_review_language: str = os.getenv("AI_REVIEW_LANGUAGE", "vi")
    telegram_enable: bool = _get_bool("TELEGRAM_ENABLE", False)
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")


@lru_cache
def get_settings() -> Settings:
    return Settings()
