# Blood Group Detection

This project predicts blood groups from fingerprint images using four trained deep-learning models and a simple FastAPI web app.

## Project Structure

```text
blood-group-detection/
├── README.md
├── .gitignore
├── requirements.txt
├── .env.example
├── backend/
│   ├── app.py
│   ├── model_handler.py
│   ├── utils.py
│   ├── config.py
│   └── __init__.py
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── script.js
│   └── .gitignore
├── models/
│   ├── resnet34_model.h5
│   ├── vgg16_model.h5
│   ├── lenet_model.keras
│   ├── alexnet_model.keras
│   └── model_configs.json
├── static/
│   └── uploads/
├── sample_data/
│   └── test_images/
└── docs/
    ├── setup.md
    └── api.md
```

## Quick Start

1. Create and activate a virtual environment.
2. Install the dependencies:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` if you want custom settings.
4. Start the API:

```bash
python -m backend.app
```

5. Open `http://localhost:8000`.

## Notes

- The frontend is plain HTML, CSS, and JavaScript for easier maintenance.
- Model settings live in [models/model_configs.json](/Users/shivamkapasiya/Downloads/blood_group_detection_system/models/model_configs.json:1).
- The two custom models are currently stored in `.keras` format because that is the format available in this project.

## Documentation

- Setup guide: [docs/setup.md](/Users/shivamkapasiya/Downloads/blood_group_detection_system/docs/setup.md:1)
- API guide: [docs/api.md](/Users/shivamkapasiya/Downloads/blood_group_detection_system/docs/api.md:1)
