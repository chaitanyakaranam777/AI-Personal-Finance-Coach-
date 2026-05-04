"""
Central configuration loaded from environment variables (.env file).
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "FinCoach AI"
    DEBUG: bool = False

    # Security
    SECRET_KEY: str = "change-me-in-production-use-openssl-rand-hex-32"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # OpenAI
    OPENAI_API_KEY: str = ""

    # Database (SQLite for local dev; swap for Postgres in prod)
    DATABASE_URL: str = "sqlite:///./fincoach.db"

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
