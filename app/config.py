from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Alle Einstellungen kommen aus Umgebungsvariablen bzw. .env – nichts ist im Code hinterlegt."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./dev.db"
    redis_url: str = "redis://localhost:6379/0"
    storage_dir: str = "./storage"

    llm_provider: str = "fake"
    llm_model: str = "claude-opus-5-5"
    llm_timeout_seconds: float = 60.0
    # Wird an das SDK übergeben, damit der Key auch aus .env wirkt (nicht nur aus der Umgebung), B-09.
    anthropic_api_key: str | None = None

    max_upload_bytes: int = 10 * 1024 * 1024
    max_pages: int = 5
    job_timeout_seconds: int = 120


@lru_cache
def get_settings() -> Settings:
    return Settings()
