"""Configuration settings for the application."""

from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "Torna Gateway"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-secret-key-change-in-production"

    # Database
    MOCK_DB: bool = True
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/torna.db"

    # JWT Settings
    JWT_SECRET_KEY: str = "jwt-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # API Settings
    API_PREFIX: str = "/api/v1"
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_PER_DAY: int = 10000

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Inference
    INFERENCE_ENGINE: str = "mock"  # mock or vllm
    VLLM_BASE_URL: str = "http://localhost:8001"

    # Vector DB
    VECTOR_DB: str = "mock"  # mock or pgvector
    VECTOR_DIMENSION: int = 1536

    # Storage
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB

    # Monitoring
    PROMETHEUS_ENABLED: bool = True
    METRICS_ENABLED: bool = True

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:8080"

    @property
    def allowed_origins_list(self) -> List[str]:
        """Parse allowed origins from comma-separated string."""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]

    @property
    def is_mock_mode(self) -> bool:
        """Check if running in mock mode."""
        return self.MOCK_DB or self.APP_ENV == "development"

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the global settings instance."""
    return settings
