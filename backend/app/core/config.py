from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Application settings, loaded from the repository-root `.env` file."""

    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    APP_NAME: str = "DocuMind AI"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"
    DEBUG: bool = True
    APP_SECRET_KEY: str = "replace_me"
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    ALLOW_PUBLIC_SIGNUP: bool = True

    # Auth
    JWT_ALGORITHM: str = "HS256"
    JWT_SECRET: str = "replace_me_at_least_32_bytes"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    REFRESH_COOKIE_NAME: str = "refresh_token"
    COOKIE_SECURE: bool = False
    COOKIE_DOMAIN: str = ""
    RATE_LIMIT_LOGIN_PER_MINUTE: int = 5
    RATE_LIMIT_REFRESH_PER_MINUTE: int = 10

    # Database / Queue
    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/documind"
    REDIS_URL: str = "redis://localhost:6379/0"

    # AI
    GEMINI_API_KEY: str = "replace_me"
    GEMINI_MODEL: str = "gemini-3.8-flash"
    GEMINI_API_BASE: str = "https://generativelanguage.googleapis.com/v1beta"
    GEMINI_TIMEOUT_SECONDS: int = 120
    MAX_SUMMARY_CHARS: int = 60000

    # RAG (v1.1)
    # EMBEDDING_DIMENSION is fixed by the document_chunks migration.
    EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIMENSION: int = 1536
    RAG_CHUNK_SIZE: int = 1000
    RAG_CHUNK_OVERLAP: int = 150
    RAG_TOP_K: int = 6
    RAG_SIMILARITY_THRESHOLD: float = 0.60
    RAG_MAX_CONTEXT_CHARS: int = 12000
    RAG_HISTORY_MESSAGES: int = 6
    CHAT_MAX_MESSAGE_CHARS: int = 2000

    # Notifications (v1.2)
    # Celery Beat runs the due-task reminder once a day at this Bangkok hour.
    NOTIFICATION_DAILY_HOUR_BANGKOK: int = 8

    # AI quota guard (v1.2 automation)
    # Self-imposed daily request budget; the worker pauses when either is spent.
    AI_DAILY_GENERATION_LIMIT: int = 15
    AI_DAILY_EMBEDDING_LIMIT: int = 200

    # Object storage
    S3_ENDPOINT_URL: str = "http://localhost:9090"
    S3_REGION: str = "us-east-1"
    S3_ACCESS_KEY: str = "s3mock"
    S3_SECRET_KEY: str = "s3mock"
    S3_BUCKET: str = "documind-files"

    # Limits
    MAX_UPLOAD_SIZE_MB: int = 20
    MAX_PDF_PAGES: int = 100
    MIN_TEXT_LENGTH: int = 50
    DAILY_FILE_QUOTA: int = 10
    DAILY_PAGE_QUOTA: int = 200
    GLOBAL_DAILY_FILE_QUOTA: int = 100
    PROCESSING_TIMEOUT_MINUTES: int = 15
    QUEUE_TIMEOUT_MINUTES: int = 30
    MAX_JOB_ATTEMPTS: int = 3

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.FRONTEND_ORIGIN.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
