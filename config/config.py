"""
Core configuration module for the startup evaluation platform.
"""
import os
from pathlib import Path
from typing import List, Optional
from pydantic import BaseSettings, validator

class Settings(BaseSettings):
    """Application settings and configuration."""

    # Google Cloud Configuration
    GOOGLE_CLOUD_PROJECT: str
    GOOGLE_APPLICATION_CREDENTIALS: Optional[str] = None
    LOCATION: str = "us-central1"

    # API Keys
    GEMINI_API_KEY: str

    # Document AI
    FORM_PROCESSOR_ID: str
    OCR_PROCESSOR_ID: str

    # BigQuery
    BIGQUERY_DATASET: str = "startup_analytics"
    BIGQUERY_TABLE: str = "financial_benchmarks"

    # Firebase
    FIREBASE_PROJECT_ID: str
    FIREBASE_PRIVATE_KEY_ID: str
    FIREBASE_PRIVATE_KEY: str
    FIREBASE_CLIENT_EMAIL: str
    FIREBASE_CLIENT_ID: str

    # Application
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    SECRET_KEY: str
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # External APIs
    CRUNCHBASE_API_KEY: Optional[str] = None
    ALPHA_VANTAGE_API_KEY: Optional[str] = None

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Logging
    LOG_LEVEL: str = "INFO"
    SENTRY_DSN: Optional[str] = None

    @validator("GOOGLE_APPLICATION_CREDENTIALS")
    def validate_credentials_path(cls, v):
        if v and not Path(v).exists():
            raise ValueError(f"Credentials file not found: {v}")
        return v

    class Config:
        env_file = ".env"
        case_sensitive = True

# Global settings instance
settings = Settings()

# Project directories
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
PROCESSED_DIR = DATA_DIR / "processed"
LOGS_DIR = PROJECT_ROOT / "logs"

# Create directories
for directory in [DATA_DIR, UPLOADS_DIR, PROCESSED_DIR, LOGS_DIR]:
    directory.mkdir(exist_ok=True, parents=True)
