---
title: Blood Group Detection API
emoji: 🩸
colorFrom: red
colorTo: pink
sdk: docker
app_port: 7860
pinned: false
---

# Blood Group Detection API

This Hugging Face Space runs the FastAPI backend for fingerprint-based blood group prediction.

## Included files

- `app.py` - FastAPI application
- `model_handler.py` - TensorFlow model loading and inference
- `utils.py` - upload validation helpers
- `models/` - trained fingerprint models
- `Dockerfile` - Docker Space build instructions

## Endpoints

- `/docs` - interactive Swagger docs
- `/status` - model and system status
- `/models` - loaded model information
- `/predict` - upload a fingerprint image for prediction

## Notes

- This Space is designed for backend/API deployment.
- The local fingerprint device helper is not available in Hugging Face Spaces because it requires hardware attached to the machine running the app.
- If you deploy this backend-only Space, upload the `models/` directory inside the same repository root as these files.
