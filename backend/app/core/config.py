"""Application configuration using pydantic-settings."""

from __future__ import annotations

from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings, populated from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ───────────────────────────────────────────────────────────────
    APP_NAME: str = "VidBrief"
    APP_ENV: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"
    CORS_ORIGINS: List[str] | str = ["http://localhost:3000", "http://localhost:5173"]

    # ── Database / Redis ──────────────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./vidbrief.db"
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Storage ───────────────────────────────────────────────────────────
    STORAGE_DIR: str = "./storage"
    UPLOAD_DIR: str = "./storage/uploads"
    OUTPUT_DIR: str = "./storage/outputs"
    TEMP_DIR: str = "./storage/temp"
    MAX_UPLOAD_SIZE_MB: int = 500

    # ── LLM ───────────────────────────────────────────────────────────────
    LLM_PROVIDER: str = "openai"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    GOOGLE_API_KEY: str = ""
    GOOGLE_MODEL: str = "gemini-1.5-pro"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-haiku-20241022"

    # ── Whisper ───────────────────────────────────────────────────────────
    WHISPER_MODEL_SIZE: str = "base"
    WHISPER_DEVICE: str = "cpu"
    WHISPER_COMPUTE_TYPE: str = "int8"

    # ── DownSub ───────────────────────────────────────────────────────────
    DOWNSUB_API_KEY: str = ""
    DOWNSUB_API_URL: str = ""

    # ── Processing ────────────────────────────────────────────────────────
    PDF_FONT_DIR: str = "./fonts"
    MAX_TRANSCRIPT_LENGTH: int = 100_000
    MAX_PROCESSING_TIME_SECONDS: int = 1800
    CHUNK_SIZE: int = 4000
    CHUNK_OVERLAP: int = 200

    # ── Validators ────────────────────────────────────────────────────────
    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | List[str]) -> List[str]:
        if isinstance(v, str):
            v = v.strip()
            if v.startswith("[") and v.endswith("]"):
                import json
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


settings = Settings()
