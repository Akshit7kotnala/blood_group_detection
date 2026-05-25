from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _env_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    if not value:
        return default
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path.resolve()


def _env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _env_list(name: str, default: str) -> tuple[str, ...]:
    raw_value = os.getenv(name, default)
    items = [item.strip() for item in raw_value.split(",") if item.strip()]
    return tuple(items or ["*"])


@dataclass(frozen=True)
class Settings:
    project_root: Path = PROJECT_ROOT
    backend_dir: Path = PROJECT_ROOT / "backend"
    frontend_dir: Path = PROJECT_ROOT / "frontend"
    static_dir: Path = _env_path("STATIC_DIR", PROJECT_ROOT / "static")
    uploads_dir: Path = _env_path("UPLOADS_DIR", PROJECT_ROOT / "static" / "uploads")
    models_dir: Path = _env_path("MODELS_DIR", PROJECT_ROOT / "models")
    model_config_path: Path = _env_path(
        "MODEL_CONFIG_PATH",
        PROJECT_ROOT / "models" / "model_configs.json",
    )
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    debug: bool = _env_bool("DEBUG", False)
    max_file_size_mb: int = int(os.getenv("MAX_FILE_SIZE_MB", "10"))
    cors_origins: tuple[str, ...] = _env_list("CORS_ORIGINS", "*")


settings = Settings()
