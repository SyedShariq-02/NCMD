"""Application configuration and filesystem paths."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
FRONTEND_INDEX_FILE = FRONTEND_DIR / "index.html"
FRONTEND_ASSETS_DIR = FRONTEND_DIR / "assets"
DEFAULT_DB_FILE = BACKEND_DIR / "backend.db"
DEFAULT_STORAGE_DIR = BACKEND_DIR / "storage"


@dataclass(frozen=True)
class Settings:
    app_name: str = "AI Vision Studio API"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    environment: str = field(default_factory=lambda: os.getenv("ENVIRONMENT", "development"))

    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_FILE}")
    )
    storage_dir: Path = field(
        default_factory=lambda: Path(os.getenv("STORAGE_DIR", str(DEFAULT_STORAGE_DIR)))
    )

    secret_key: str = field(
        default_factory=lambda: os.getenv("SECRET_KEY", "change_this_for_production")
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    refresh_token_expire_days: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "*").split(",")
            if origin.strip()
        )
    )


settings = Settings()
