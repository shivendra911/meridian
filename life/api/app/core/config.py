"""
Configuration settings for Meridian Life API.
"""
from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[str(BASE_DIR / ".env"), ".env"],
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    ENVIRONMENT: str = "development"
    APP_NAME: str = "meridian-life-api"
    DEBUG: bool = True
    PORT: int = 8020

    # Life Layer Database (SQLite in dev, PostgreSQL in prod)
    DATABASE_URL: str = f"sqlite+aiosqlite:///{(BASE_DIR / 'life.db').resolve().as_posix()}"

    @field_validator("DATABASE_URL", mode="before")
    def assemble_db_connection(cls, v: str | None) -> str:
        if isinstance(v, str):
            if v.startswith("postgres://"):
                v = v.replace("postgres://", "postgresql+asyncpg://", 1)
            elif v.startswith("postgresql://") and not v.startswith("postgresql+asyncpg://"):
                v = v.replace("postgresql://", "postgresql+asyncpg://", 1)
            if "sslmode=" in v:
                v = v.replace("sslmode=", "ssl=")
            if v.startswith("sqlite+aiosqlite:///./"):
                rel_path = v.replace("sqlite+aiosqlite:///./", "", 1)
                db_path = (BASE_DIR / rel_path).resolve().as_posix()
                v = f"sqlite+aiosqlite:///{db_path}"
        return v or f"sqlite+aiosqlite:///{(BASE_DIR / 'life.db').resolve().as_posix()}"

    # JWT Authentication
    JWT_SECRET: str = "meridian_life_super_secret_jwt_key_32bytes"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # Inter-Service Connectivity
    MARKET_SERVICE_URL: str = "http://127.0.0.1:8010"
    MARKET_SERVICE_KEY: str | None = None
    PLACEFLOW_BASE_URL: str = "http://127.0.0.1:8000"

    CORS_ORIGINS: list[str] = ["*"]

    # Gemini AI Intelligence
    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_TIMEOUT_SECONDS: float = 10.0


settings = Settings()
