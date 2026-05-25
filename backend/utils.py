from __future__ import annotations

from io import BytesIO
from pathlib import Path
import re
from typing import Any

from fastapi import HTTPException
from PIL import Image, UnidentifiedImageError


ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def ensure_directories(*directories: Path) -> None:
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)


def validate_upload_file(
    filename: str | None,
    content: bytes,
    max_file_size_bytes: int,
) -> dict[str, Any]:
    if not filename:
        raise HTTPException(status_code=400, detail="File name is missing.")

    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    if len(content) > max_file_size_bytes:
        max_mb = max_file_size_bytes // (1024 * 1024)
        raise HTTPException(status_code=400, detail=f"File is larger than {max_mb} MB.")

    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Use: {allowed}")

    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()

        with Image.open(BytesIO(content)) as image:
            width, height = image.size
            image_format = image.format or "UNKNOWN"
    except UnidentifiedImageError as exc:
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid image.") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail="The uploaded image could not be read.") from exc

    return {
        "width": width,
        "height": height,
        "format": image_format,
    }


def build_upload_path(uploads_dir: Path, request_id: str, original_name: str | None) -> Path:
    extension = Path(original_name or "upload.jpg").suffix.lower() or ".jpg"
    safe_extension = re.sub(r"[^a-z0-9.]", "", extension)
    return uploads_dir / f"{request_id}{safe_extension}"


def save_bytes(destination: Path, content: bytes) -> None:
    destination.write_bytes(content)


def remove_file(path: Path) -> None:
    if path.exists():
        path.unlink()
