"""Central configuration for environment-driven settings."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "LingoGuide AI"
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_chat_model: str = "gpt-4o-mini"
    openai_whisper_model: str = "whisper-1"
    hf_image_model: str = "nlpconnect/vit-gpt2-image-captioning"
    cors_origins: list[str] = ["*"]
    progress_store_path: Path = BASE_DIR / "models" / "mock_progress.json"
    lesson_seed_path: Path = BASE_DIR / "models" / "sample_lessons.json"
    max_chat_history: int = 8


@lru_cache
def get_settings() -> Settings:
    """Memoized settings accessor for dependency injection style usage."""
    return Settings()


settings = get_settings()
