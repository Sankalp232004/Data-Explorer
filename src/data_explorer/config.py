from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class AppConfig:
    """Runtime configuration resolved from environment variables."""

    upload_dir: Path = BASE_DIR / "uploads"
    sample_dir: Path = BASE_DIR / "sample_data"
    max_content_length: int = 10 * 1024 * 1024  # 10 MB
    max_preview_rows: int = 25
    max_profile_rows: int = 100_000
    secret_key: str = "dev-local-session-key"
    debug: bool = False
    allowed_extensions: frozenset[str] = frozenset({".csv"})

    @classmethod
    def from_env(cls) -> AppConfig:
        upload_env = os.environ.get("DATA_EXPLORER_UPLOAD_DIR")
        max_mb = os.environ.get("DATA_EXPLORER_MAX_UPLOAD_MB", "10")
        try:
            max_bytes = max(1, int(max_mb)) * 1024 * 1024
        except ValueError:
            max_bytes = 10 * 1024 * 1024

        return cls(
            upload_dir=Path(upload_env).resolve() if upload_env else (BASE_DIR / "uploads").resolve(),
            sample_dir=(BASE_DIR / "sample_data").resolve(),
            max_content_length=max_bytes,
            secret_key=os.environ.get("SECRET_KEY", os.urandom(24).hex()),
            debug=os.environ.get("FLASK_DEBUG", "").lower() in {"1", "true", "yes"},
        )
