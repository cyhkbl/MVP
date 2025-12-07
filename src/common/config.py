from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment or defaults."""

    DB_URL: str = "sqlite:///./data/app.db"
    DATA_DIR: str = "./data"
    RAW_DIR: str | None = None
    STAGED_DIR: str | None = None
    LOG_DIR: str | None = None
    QPS: int = 2
    RETRY: int = 3
    TIMEOUT: int = 30

    @field_validator("QPS", "RETRY", "TIMEOUT")
    @classmethod
    def _positive_int(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("Must be positive")
        return v

    @model_validator(mode="after")
    def _derive_dirs(self) -> "Settings":
        base = Path(self.DATA_DIR)
        self.RAW_DIR = str(base / "raw") if self.RAW_DIR is None else self.RAW_DIR
        self.STAGED_DIR = str(base / "staged") if self.STAGED_DIR is None else self.STAGED_DIR
        self.LOG_DIR = str(base / "logs") if self.LOG_DIR is None else self.LOG_DIR
        return self

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    # Lazily ensure base directories exist to keep downstream modules simple.
    for path in (
        Path(settings.DATA_DIR),
        Path(settings.RAW_DIR),
        Path(settings.STAGED_DIR),
        Path(settings.LOG_DIR),
    ):
        path.mkdir(parents=True, exist_ok=True)
    return settings
