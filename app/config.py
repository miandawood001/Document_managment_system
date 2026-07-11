"""
config.py
---------
Central place for all settings (so you never hard-code secrets or paths
inside your business logic). Values are read from environment variables
(or a .env file) using pydantic-settings.

Beginner note: never commit your real .env file to git. Only commit
.env.example with placeholder values.
"""

from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # --- General ---
    APP_NAME: str = "Document Workflow API"
    ENV: str = "development"

    # --- Database ---
    DATABASE_URL: str = "sqlite:///./app.db"

    # --- Auth / JWT ---
    SECRET_KEY: str = "CHANGE_ME_TO_A_LONG_RANDOM_STRING"  # override in .env!
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # --- File uploads ---
    UPLOAD_DIR: Path = Path(__file__).resolve().parent / "uploads"
    MAX_FILE_SIZE_MB: int = 10
    ALLOWED_EXTENSIONS: set[str] = {".pdf", ".doc", ".docx", ".png", ".jpg", ".jpeg"}

    # --- AWS S3 ---
   # --- AWS S3 ---
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-2"
    S3_BUCKET_NAME: str = "trainee-test-assets"

    # --- Public links ---
    PUBLIC_BASE_URL: str = "http://localhost:8000"

    class Config:
        env_file = ".env"


settings = Settings()

settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)