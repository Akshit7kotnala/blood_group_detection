#!/usr/bin/env python3
"""
Helpers for talking to a local fingerprint device capture service.

The helper service is expected to run on the same machine and expose:
- GET  /health   -> JSON status payload
- POST /capture  -> image bytes for the captured fingerprint
"""

from __future__ import annotations

import os
from typing import Dict

import httpx


DEVICE_SCANNER_URL = os.getenv("DEVICE_SCANNER_URL", "http://127.0.0.1:9100").rstrip("/")
DEVICE_SCANNER_TIMEOUT = float(os.getenv("DEVICE_SCANNER_TIMEOUT", "30"))


async def get_device_scanner_status() -> Dict:
    """Return availability details for the local scanner helper service."""
    health_url = f"{DEVICE_SCANNER_URL}/health"

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(health_url)
            response.raise_for_status()
            payload = response.json()
    except Exception as exc:
        return {
            "available": False,
            "configured_url": DEVICE_SCANNER_URL,
            "message": f"Scanner helper unavailable: {exc}"
        }

    return {
        "available": True,
        "configured_url": DEVICE_SCANNER_URL,
        "message": payload.get("message", "Scanner helper is ready"),
        "helper_status": payload
    }


async def capture_device_fingerprint() -> Dict:
    """Capture a fingerprint image from the local helper service."""
    capture_url = f"{DEVICE_SCANNER_URL}/capture"

    async with httpx.AsyncClient(timeout=DEVICE_SCANNER_TIMEOUT) as client:
        response = await client.post(capture_url)
        response.raise_for_status()

    content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
    extension_map = {
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/bmp": ".bmp",
        "image/tiff": ".tiff",
    }
    file_extension = extension_map.get(content_type, ".png")

    return {
        "content": response.content,
        "content_type": content_type or "image/png",
        "file_extension": file_extension,
    }
