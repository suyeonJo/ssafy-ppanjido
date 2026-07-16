from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ 디렉터리 (config.py 기준: app/core/config.py -> 3단계 위)
BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    # --- 앱 메타 ---
    APP_NAME: str = "꿈돌이 빵지도 API"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # --- API ---
    API_PREFIX: str = "/api"

    # --- 데이터베이스 ---
    DATABASE_URL: str = "sqlite:///./ppangjido.db"

    # --- CORS ---
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://ssafy-ppanjido.netlify.app",
    ]

    # --- OpenAI ---
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gpt-5-mini"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()