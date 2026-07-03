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
    ai_enable: bool = _get_bool("AI_ENABLE", False)
    ai_provider: str = os.getenv("AI_PROVIDER", "mock")
    ai_api_key: str = os.getenv("AI_API_KEY", "")
    ai_model: str = os.getenv("AI_MODEL", "")
    telegram_enable: bool = _get_bool("TELEGRAM_ENABLE", False)
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")


@lru_cache
def get_settings() -> Settings:
    return Settings()
