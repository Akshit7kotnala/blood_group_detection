# Setup Guide

## 1. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

## 2. Install dependencies

```bash
pip install -r requirements.txt
```

## 3. Check the models folder

Make sure these files exist inside `models/`:

- `resnet34_model.h5`
- `vgg16_model.h5`
- `lenet_model.keras`
- `alexnet_model.keras`
- `model_configs.json`

## 4. Start the project

```bash
python -m backend.app
```

Then open `http://localhost:8000`.

## 5. Optional environment settings

Copy `.env.example` to `.env` and change values if you want a different host, port, upload path, or model path. The backend loads `.env` automatically on startup.
