from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[4] / ".env"
_API_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env files."""

    model_config = SettingsConfigDict(
        env_file=(_API_ENV, _ROOT_ENV),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Career Intelligence Assistant API"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"

    # LLM providers
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    groq_api_key: str = ""
    groq_vision_model: str = "qwen/qwen3.8-27b"
    groq_title_model: str = "openai/gpt-oss-120b"

    # Supabase
    supabase_url: str = ""
    supabase_key: str = ""

    # PDF extraction settings
    pdf_render_dpi: int = 200
    max_vision_pages: int = 3

    # CORS origins for local Next.js & Firebase Hosting
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://career-intelligence-assistant.web.app",
        "https://career-intelligence-assistant.firebaseapp.com",
    ]
    cors_origin_regex: str | None = r"^https?://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+)(:\d+)?$"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
