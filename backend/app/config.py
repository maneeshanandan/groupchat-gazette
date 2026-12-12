"""Application configuration loaded from environment variables (and backend/.env).

Secrets are never logged or returned by the API. `Settings.public_summary()` is the only
representation that leaves this module.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = Field(default="development", description="development | production | test")

    # Storage
    data_dir: Path = Field(default=REPO_DIR / "data")
    data_encryption_key: SecretStr = Field(default=SecretStr(""))
    retention_hours: int = Field(default=72, ge=1, le=24 * 90)

    # Uploads
    max_upload_mb: int = Field(default=50, ge=1, le=500)
    max_messages: int = Field(default=400_000, ge=100)

    # Gemini
    gemini_api_key: SecretStr = Field(default=SecretStr(""))
    gemini_model_analysis: str = "gemini-3.8-flash"
    gemini_model_fast: str = "gemini-3.5-flash-lite"
    gemini_model_image: str = "gemini-3.1-flash-image"
    gemini_timeout_seconds: int = Field(default=180, ge=10, le=900)
    gemini_max_retries: int = Field(default=4, ge=0, le=10)
    gemini_max_concurrency: int = Field(default=4, ge=1, le=32)

    # Pipeline sizing
    chunk_target_tokens: int = Field(default=24_000, ge=2_000)
    chunk_overlap_messages: int = Field(default=12, ge=0, le=200)

    # Web
    access_code: SecretStr = Field(default=SecretStr(""), description="Shared code required to use a hosted app")
    # Public mode: no access code, but per-visitor and daily caps on work that costs money or disk.
    public_mode: bool = False
    public_ai_per_client_hour: int = Field(default=6, ge=1)
    public_ai_per_day: int = Field(default=40, ge=1)
    public_uploads_per_client_hour: int = Field(default=10, ge=1)
    cookie_secure: bool = False
    allowed_origins: str = "http://localhost:3000"

    @field_validator("data_dir")
    @classmethod
    def _absolute(cls, v: Path) -> Path:
        return v if v.is_absolute() else (REPO_DIR / v).resolve()

    @property
    def db_path(self) -> Path:
        return self.data_dir / "app.db"

    @property
    def images_dir(self) -> Path:
        return self.data_dir / "images"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def ai_configured(self) -> bool:
        return bool(self.gemini_api_key.get_secret_value().strip())

    def config_errors(self) -> list[str]:
        """Return human-readable startup configuration problems (never containing secret values)."""
        errors: list[str] = []
        if not self.data_encryption_key.get_secret_value().strip():
            errors.append(
                "DATA_ENCRYPTION_KEY is not set. Run `python -m scripts.generate_key` in backend/ "
                "to create backend/.env with a fresh key."
            )
        return errors

    def public_summary(self) -> dict[str, object]:
        return {
            "environment": self.environment,
            "ai_configured": self.ai_configured,
            "models": {
                "analysis": self.gemini_model_analysis,
                "fast": self.gemini_model_fast,
                "image": self.gemini_model_image,
            },
            "max_upload_mb": self.max_upload_mb,
            "retention_hours": self.retention_hours,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
