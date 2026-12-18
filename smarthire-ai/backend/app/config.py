"""Application configuration using Pydantic Settings."""
from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    APP_NAME: str = "SmartHire AI"
    APP_TAGLINE: str = "Discover. Match. Prepare. Get Hired."
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    SECRET_KEY: str = "dev-only-insecure-secret-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'smarthire.db').as_posix()}"

    # AI API
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # Job Search APIs
    ADZUNA_APP_ID: str = ""
    ADZUNA_APP_KEY: str = ""
    ADZUNA_COUNTRY: str = "in"
    RAPIDAPI_KEY: str = ""
    ENABLE_REMOTIVE_PUBLIC_API: bool = False

    # Optional Integrations
    GOOGLE_CALENDAR_ENABLED: bool = False
    GOOGLE_GMAIL_ENABLED: bool = False
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""

    # Operational Limits
    MAX_UPLOAD_SIZE_MB: int = 5
    RATE_LIMIT_PER_MINUTE: int = 120
    CACHE_TTL_SECONDS: int = 600
    UPLOAD_DIR: Path = BASE_DIR / "uploads"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def ai_enabled(self) -> bool:
        key = (self.GEMINI_API_KEY or "").strip()
        return bool(key and not key.startswith("your_"))

    @property
    def adzuna_enabled(self) -> bool:
        return bool(
            self.ADZUNA_APP_ID
            and self.ADZUNA_APP_KEY
            and not self.ADZUNA_APP_ID.startswith("your_")
        )

    @property
    def jsearch_enabled(self) -> bool:
        return bool(self.RAPIDAPI_KEY and not self.RAPIDAPI_KEY.startswith("your_"))


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return settings
