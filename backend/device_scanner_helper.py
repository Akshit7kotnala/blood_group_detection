#!/usr/bin/env python3
"""
Local fingerprint device helper scaffold.

Run this on the same machine as the external fingerprint scanner. Replace the
placeholder capture logic with vendor SDK calls that return a fingerprint image.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse


app = FastAPI(
    title="Fingerprint Device Helper",
    description="Local helper service for external fingerprint scanner capture",
    version="0.1.0",
)


SAMPLE_IMAGE = os.getenv("DEVICE_SCANNER_SAMPLE_IMAGE", "").strip()


@app.get("/health")
async def health():
    """Basic health endpoint used by the main app to detect helper availability."""
    using_sample_image = bool(SAMPLE_IMAGE and Path(SAMPLE_IMAGE).exists())
    message = (
        "Scanner helper is running with sample-image mode"
        if using_sample_image
        else "Scanner helper is running; hardware capture is not implemented yet"
    )
    return {
        "status": "healthy",
        "message": message,
        "sample_image_mode": using_sample_image,
    }


@app.post("/capture")
async def capture():
    """
    Capture an image from the fingerprint scanner.

    Replace the sample-image branch with vendor SDK logic such as:
    1. Open scanner connection
    2. Wait for finger placement
    3. Capture fingerprint image
    4. Save/export to PNG
    5. Return the saved image
    """
    if SAMPLE_IMAGE and Path(SAMPLE_IMAGE).exists():
        return FileResponse(SAMPLE_IMAGE, media_type="image/png", filename="fingerprint_device_scan.png")

    raise HTTPException(
        status_code=501,
        detail=(
            "Hardware capture is not implemented in backend/device_scanner_helper.py yet. "
            "Integrate your fingerprint device SDK inside the /capture handler."
        )
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.device_scanner_helper:app",
        host="127.0.0.1",
        port=9100,
        reload=True,
        log_level="info",
    )
