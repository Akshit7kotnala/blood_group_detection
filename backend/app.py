from __future__ import annotations

import logging
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import uvicorn

from .config import settings
from .model_handler import BloodGroupModelHandler
from .utils import (
    build_upload_path,
    ensure_directories,
    remove_file,
    save_bytes,
    validate_upload_file,
)

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

ensure_directories(settings.static_dir, settings.uploads_dir)
model_handler = BloodGroupModelHandler(settings.models_dir, settings.model_config_path)

app = FastAPI(
    title="Blood Group Detection API",
    description="Upload a fingerprint image and get blood-group predictions.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")


class PredictionItem(BaseModel):
    prediction: str | None = None
    confidence: float = 0.0
    probabilities: dict[str, float] = Field(default_factory=dict)
    description: str = ""
    validation_accuracy: float = 0.0
    error: str | None = None


class PredictionResponse(BaseModel):
    request_id: str
    filename: str
    file_size: int
    image_info: dict[str, object]
    predictions: dict[str, PredictionItem]
    consensus: dict[str, object]
    processing_time: float


def _frontend_file(name: str) -> Path:
    return settings.frontend_dir / name


@app.get("/", include_in_schema=False)
async def read_index() -> FileResponse:
    return FileResponse(_frontend_file("index.html"))


@app.get("/style.css", include_in_schema=False)
async def read_styles() -> FileResponse:
    return FileResponse(_frontend_file("style.css"), media_type="text/css")


@app.get("/script.js", include_in_schema=False)
async def read_script() -> FileResponse:
    return FileResponse(_frontend_file("script.js"), media_type="application/javascript")


@app.get("/health")
async def health() -> dict[str, object]:
    return {
        "status": "ok",
        "models_loaded": model_handler.loaded_model_count,
        "total_models": model_handler.total_model_count,
    }


@app.get("/status")
async def status() -> dict[str, object]:
    return {
        "status": "healthy" if model_handler.loaded_model_count else "degraded",
        "models_loaded": model_handler.loaded_model_count,
        "total_models": model_handler.total_model_count,
        "models": model_handler.get_model_info(),
    }


@app.get("/models")
async def models() -> dict[str, object]:
    return {
        "class_labels": model_handler.class_labels,
        "models": model_handler.get_model_info(),
    }


@app.post("/predict", response_model=PredictionResponse)
async def predict(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
) -> PredictionResponse:
    content = await file.read()
    image_info = validate_upload_file(
        filename=file.filename,
        content=content,
        max_file_size_bytes=settings.max_file_size_mb * 1024 * 1024,
    )

    request_id = str(uuid4())
    upload_path = build_upload_path(settings.uploads_dir, request_id, file.filename)
    save_bytes(upload_path, content)

    started_at = perf_counter()

    try:
        raw_results = model_handler.predict_all(upload_path)
    except Exception as exc:
        logger.exception("Prediction failed for %s", request_id)
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        background_tasks.add_task(remove_file, upload_path)

    predictions = {
        model_name: PredictionItem(**result)
        for model_name, result in raw_results["predictions"].items()
    }

    return PredictionResponse(
        request_id=request_id,
        filename=file.filename or upload_path.name,
        file_size=len(content),
        image_info=image_info,
        predictions=predictions,
        consensus=raw_results["consensus"],
        processing_time=round(perf_counter() - started_at, 4),
    )


if __name__ == "__main__":
    uvicorn.run(
        "backend.app:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
