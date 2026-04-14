#!/usr/bin/env python3
"""
FastAPI Backend for Blood Group Detection System
Provides REST API endpoints for model inference
"""

import os
import uuid
import shutil
from datetime import datetime
from typing import Dict, List, Optional
import logging
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

try:
    from .model_handler import BloodGroupModelHandler
    from .device_scanner import get_device_scanner_status, capture_device_fingerprint
    from .utils import validate_image, create_response_format
except ImportError:
    from model_handler import BloodGroupModelHandler
    from device_scanner import get_device_scanner_status, capture_device_fingerprint
    from utils import validate_image, create_response_format

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent if (BACKEND_DIR.parent / "models").exists() or (BACKEND_DIR.parent / "frontend").exists() else BACKEND_DIR
UPLOADS_DIR = PROJECT_ROOT / "uploads"
STATIC_DIR = PROJECT_ROOT / "static"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
MODELS_DIR = PROJECT_ROOT / "models"

# Initialize FastAPI app
app = FastAPI(
    title="Blood Group Detection API",
    description="AI-powered blood group detection from fingerprint images",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
UPLOADS_DIR.mkdir(exist_ok=True)
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Initialize model handler
model_handler = BloodGroupModelHandler(models_dir=MODELS_DIR)

# Pydantic models for API responses
class PredictionResult(BaseModel):
    model_name: Optional[str] = None
    prediction: Optional[str] = None
    confidence: float = 0.0
    probabilities: Dict[str, float] = {}
    description: Optional[str] = None
    error: Optional[str] = None

class CompletePredictionResponse(BaseModel):
    request_id: str
    timestamp: str
    filename: str
    file_size: int
    predictions: Dict[str, PredictionResult]
    consensus: Dict
    processing_time: float
    status: str

class ModelInfo(BaseModel):
    description: str
    loaded: bool
    input_size: List[int]
    parameters: str

class SystemStatus(BaseModel):
    status: str
    models_loaded: int
    total_models: int
    model_info: Dict[str, ModelInfo]
    uptime: str


class DeviceScannerStatus(BaseModel):
    available: bool
    configured_url: str
    message: str
    helper_status: Optional[Dict] = None

# Global variables for tracking
start_time = datetime.now()
request_count = 0

@app.on_event("startup")
async def startup_event():
    """Initialize system on startup"""
    logger.info("🚀 Starting Blood Group Detection API...")
    logger.info(f"📊 Loaded {len([m for m in model_handler.models.values() if m is not None])}/4 models")

# Serve static frontend files first (specific routes)
@app.get("/style.css")
async def serve_css():
    """Serve CSS file"""
    frontend_file = FRONTEND_DIR / "style.css"
    if frontend_file.exists():
        return FileResponse(str(frontend_file), media_type="text/css")
    raise HTTPException(status_code=404, detail="CSS file not found")

@app.get("/script.js")
async def serve_js():
    """Serve JavaScript file"""
    frontend_file = FRONTEND_DIR / "script.js"
    if frontend_file.exists():
        return FileResponse(str(frontend_file), media_type="application/javascript")
    raise HTTPException(status_code=404, detail="JS file not found")

@app.get("/")
async def root():
    """Serve the frontend HTML file"""
    frontend_path = FRONTEND_DIR / "index.html"
    if frontend_path.exists():
        return FileResponse(str(frontend_path), media_type="text/html")
    else:
        return HTMLResponse(
            """
            <!doctype html>
            <html lang="en">
            <head>
                <meta charset="utf-8">
                <meta name="viewport" content="width=device-width, initial-scale=1">
                <title>Blood Group Detection API</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 0; background: #f7fafc; color: #1a202c; }
                    main { max-width: 720px; margin: 0 auto; padding: 48px 24px; }
                    h1 { margin-bottom: 12px; }
                    p { line-height: 1.6; }
                    ul { padding-left: 20px; }
                    a { color: #c53030; }
                    .card { background: white; border-radius: 16px; padding: 24px; box-shadow: 0 10px 35px rgba(15, 23, 42, 0.08); }
                </style>
            </head>
            <body>
                <main>
                    <div class="card">
                        <h1>Blood Group Detection API</h1>
                        <p>This Hugging Face Space is running the FastAPI backend for fingerprint-based blood group prediction.</p>
                        <ul>
                            <li><a href="/docs">Interactive API docs</a></li>
                            <li><a href="/status">System status</a></li>
                            <li><a href="/models">Loaded models</a></li>
                            <li><a href="/health">Health check</a></li>
                        </ul>
                        <p>Use the <code>/predict</code> endpoint to upload a fingerprint image for inference.</p>
                    </div>
                </main>
            </body>
            </html>
            """
        )

@app.get("/status", response_model=SystemStatus)
async def get_system_status():
    """Get system status and model information"""
    global request_count, start_time
    
    model_info = model_handler.get_model_info()
    models_loaded = len([info for info in model_info.values() if info['loaded']])
    
    uptime = str(datetime.now() - start_time).split('.')[0]
    
    return SystemStatus(
        status="healthy" if models_loaded > 0 else "degraded",
        models_loaded=models_loaded,
        total_models=len(model_info),
        model_info=model_info,
        uptime=uptime
    )

@app.get("/models")
async def get_model_information():
    """Get detailed information about all models"""
    return {
        "models": model_handler.get_model_info(),
        "class_labels": model_handler.class_labels,
        "total_classes": len(model_handler.class_labels)
    }


@app.get("/device-scanner/status", response_model=DeviceScannerStatus)
async def get_fingerprint_device_status():
    """Report whether a local fingerprint helper service is reachable."""
    return DeviceScannerStatus(**await get_device_scanner_status())


@app.post("/device-scanner/capture")
async def capture_fingerprint_from_device():
    """
    Capture a fingerprint image from a local helper service and return it as a file response.
    The frontend can preview this image and submit it through the existing /predict endpoint.
    """
    try:
        captured = await capture_device_fingerprint()
    except Exception as e:
        logger.error(f"❌ Device capture error: {str(e)}")
        raise HTTPException(
            status_code=503,
            detail=(
                "Fingerprint device capture failed. Make sure the local scanner helper "
                "service is running and the hardware SDK is available."
            )
        )

    return Response(
        content=captured["content"],
        media_type=captured["content_type"],
        headers={
            "Content-Disposition": (
                f'inline; filename="fingerprint_device_scan{captured["file_extension"]}"'
            )
        }
    )

@app.post("/predict", response_model=CompletePredictionResponse)
async def predict_blood_group(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    Main prediction endpoint
    Upload fingerprint image and get predictions from all models
    """
    global request_count
    request_count += 1
    
    start_time_request = datetime.now()
    request_id = str(uuid.uuid4())
    
    logger.info(f"📤 New prediction request: {request_id}")
    
    try:
        # Validate uploaded file
        validation_result = validate_image(file)
        if not validation_result["valid"]:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid image: {validation_result['error']}"
            )
        
        # Save uploaded file
        file_extension = os.path.splitext(file.filename)[1]
        temp_filename = f"{request_id}{file_extension}"
        temp_filepath = UPLOADS_DIR / temp_filename
        
        with open(temp_filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Get file size
        file_size = temp_filepath.stat().st_size
        
        logger.info(f"💾 Saved file: {temp_filename} ({file_size} bytes)")
        
        # Run predictions on all models
        prediction_results = model_handler.predict_all_models(str(temp_filepath))
        
        # Format results
        formatted_predictions = {}
        for model_name, result in prediction_results.items():
            if model_name != 'consensus':
                formatted_predictions[model_name] = PredictionResult(**result)
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time_request).total_seconds()
        
        # Schedule cleanup
        background_tasks.add_task(cleanup_temp_file, str(temp_filepath))
        
        # Create response
        response = CompletePredictionResponse(
            request_id=request_id,
            timestamp=datetime.now().isoformat(),
            filename=file.filename,
            file_size=file_size,
            predictions=formatted_predictions,
            consensus=prediction_results['consensus'],
            processing_time=processing_time,
            status="success"
        )
        
        logger.info(f"✅ Prediction completed: {request_id} ({processing_time:.2f}s)")
        
        return response
        
    except Exception as e:
        logger.error(f"❌ Prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

@app.post("/predict/{model_name}")
async def predict_single_model(
    model_name: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    Single model prediction endpoint
    """
    if model_name not in model_handler.model_configs:
        raise HTTPException(
            status_code=404, 
            detail=f"Model '{model_name}' not found. Available models: {list(model_handler.model_configs.keys())}"
        )
    
    request_id = str(uuid.uuid4())
    start_time_request = datetime.now()
    
    try:
        # Validate and save file
        validation_result = validate_image(file)
        if not validation_result["valid"]:
            raise HTTPException(status_code=400, detail=validation_result['error'])
        
        file_extension = os.path.splitext(file.filename)[1]
        temp_filename = f"{request_id}{file_extension}"
        temp_filepath = UPLOADS_DIR / temp_filename
        
        with open(temp_filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Run single model prediction
        result = model_handler.predict_single_model(str(temp_filepath), model_name)
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time_request).total_seconds()
        
        # Schedule cleanup
        background_tasks.add_task(cleanup_temp_file, str(temp_filepath))
        
        # Add metadata
        result.update({
            "request_id": request_id,
            "timestamp": datetime.now().isoformat(),
            "processing_time": processing_time
        })
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Single model prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/analytics")
async def get_analytics():
    """Get basic analytics about API usage"""
    global request_count, start_time
    
    uptime = (datetime.now() - start_time).total_seconds()
    
    return {
        "total_requests": request_count,
        "uptime_seconds": uptime,
        "requests_per_hour": (request_count / uptime * 3600) if uptime > 0 else 0,
        "models_available": len([m for m in model_handler.models.values() if m is not None]),
        "supported_formats": [".jpg", ".jpeg", ".png", ".bmp"],
        "max_file_size_mb": 10
    }

@app.delete("/cleanup")
async def cleanup_uploads():
    """Clean up old uploaded files"""
    try:
        uploads_dir = UPLOADS_DIR
        if uploads_dir.exists():
            files_removed = 0
            for filename in uploads_dir.iterdir():
                if filename.is_file():
                    filename.unlink()
                    files_removed += 1
            
            return {"message": f"Cleaned up {files_removed} files"}
        else:
            return {"message": "No uploads directory found"}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cleanup failed: {str(e)}")

# Background task functions
async def cleanup_temp_file(filepath: str):
    """Remove temporary file after processing"""
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
            logger.info(f"🗑️ Cleaned up: {filepath}")
    except Exception as e:
        logger.error(f"❌ Cleanup error: {str(e)}")

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"error": "Endpoint not found", "message": "Please check the API documentation at /docs"}
    )

@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "message": "Please try again later"}
    )

# Health check endpoint
@app.get("/health")
async def health_check():
    """Simple health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    print("🚀 Starting Blood Group Detection API Server...")
    print("📊 API Documentation: http://localhost:8000/docs")
    print("🔍 Interactive API: http://localhost:8000/redoc")

    app_import_path = "backend.app:app" if (PROJECT_ROOT / "backend").exists() else "app:app"

    uvicorn.run(
        app_import_path,
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
        app_dir=str(PROJECT_ROOT),
        reload_dirs=[str(PROJECT_ROOT)],
    )
