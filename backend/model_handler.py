from __future__ import annotations

from dataclasses import dataclass
import json
import logging
from pathlib import Path
import tempfile
from typing import Any
import zipfile

import numpy as np
import tensorflow as tf
from tensorflow.keras.applications.resnet50 import preprocess_input as resnet_preprocess
from tensorflow.keras.applications.vgg16 import preprocess_input as vgg16_preprocess
from tensorflow.keras.models import load_model
from tensorflow.keras.utils import img_to_array, load_img

logger = logging.getLogger(__name__)


class CompatDense(tf.keras.layers.Dense):
    """Drops keys that older Keras builds do not understand."""

    @classmethod
    def from_config(cls, config: dict[str, Any]) -> "CompatDense":
        clean_config = dict(config)
        clean_config.pop("quantization_config", None)
        return super().from_config(clean_config)


@dataclass(frozen=True)
class ModelSpec:
    name: str
    filename: str
    input_size: tuple[int, int]
    preprocess: str
    description: str
    validation_accuracy: float


class BloodGroupModelHandler:
    def __init__(self, models_dir: Path, config_path: Path) -> None:
        self.models_dir = Path(models_dir)
        self.config_path = Path(config_path)
        self.class_labels: list[str] = []
        self.model_specs: dict[str, ModelSpec] = {}
        self.models: dict[str, Any] = {}
        self._preprocessors = {
            "resnet": resnet_preprocess,
            "vgg16": vgg16_preprocess,
            "normalize": self._normalize,
        }

        self._load_config()
        self._load_models()

    @property
    def loaded_model_count(self) -> int:
        return sum(model is not None for model in self.models.values())

    @property
    def total_model_count(self) -> int:
        return len(self.model_specs)

    def _load_config(self) -> None:
        with self.config_path.open("r", encoding="utf-8") as file:
            config = json.load(file)

        self.class_labels = config["class_labels"]
        self.model_specs = {
            name: ModelSpec(
                name=name,
                filename=details["filename"],
                input_size=tuple(details["input_size"]),
                preprocess=details["preprocess"],
                description=details["description"],
                validation_accuracy=float(details["validation_accuracy"]),
            )
            for name, details in config["models"].items()
        }

    def _load_models(self) -> None:
        for model_name, spec in self.model_specs.items():
            model_path = self.models_dir / spec.filename
            if not model_path.exists():
                logger.warning("Model file missing: %s", model_path)
                self.models[model_name] = None
                continue

            try:
                self.models[model_name] = self._load_model_file(model_path)
                logger.info("Loaded %s from %s", model_name, spec.filename)
            except Exception as exc:
                logger.exception("Failed to load %s", model_name)
                self.models[model_name] = None
                logger.error("%s", exc)

    def _load_model_file(self, model_path: Path) -> Any:
        try:
            return load_model(str(model_path), compile=False)
        except Exception:
            logger.warning("Retrying model load with compatibility mode: %s", model_path.name)

        if model_path.suffix == ".keras":
            sanitized_path = self._create_sanitized_keras_copy(model_path)
            try:
                return load_model(
                    str(sanitized_path),
                    compile=False,
                    safe_mode=False,
                    custom_objects={"Dense": CompatDense},
                )
            finally:
                sanitized_path.unlink(missing_ok=True)

        return load_model(
            str(model_path),
            compile=False,
            custom_objects={"Dense": CompatDense},
        )

    def _create_sanitized_keras_copy(self, model_path: Path) -> Path:
        temp_file = tempfile.NamedTemporaryFile(suffix=".keras", delete=False)
        temp_file.close()

        with zipfile.ZipFile(model_path, "r") as source_zip, zipfile.ZipFile(temp_file.name, "w") as target_zip:
            for member in source_zip.infolist():
                data = source_zip.read(member.filename)
                if member.filename == "config.json":
                    config = json.loads(data)
                    self._strip_unsupported_keys(config)
                    data = json.dumps(config).encode("utf-8")
                target_zip.writestr(member, data)

        return Path(temp_file.name)

    def _strip_unsupported_keys(self, value: Any) -> None:
        if isinstance(value, dict):
            value.pop("quantization_config", None)
            for nested_value in value.values():
                self._strip_unsupported_keys(nested_value)
        elif isinstance(value, list):
            for item in value:
                self._strip_unsupported_keys(item)

    def _normalize(self, image_array: np.ndarray) -> np.ndarray:
        return image_array / 255.0

    def _prepare_image(self, image_path: Path, spec: ModelSpec) -> np.ndarray:
        image = load_img(image_path, target_size=spec.input_size)
        image_array = img_to_array(image).astype("float32")
        image_array = np.expand_dims(image_array, axis=0)
        return self._preprocessors[spec.preprocess](image_array)

    def predict_model(self, image_path: Path, model_name: str) -> dict[str, Any]:
        spec = self.model_specs[model_name]
        model = self.models[model_name]

        if model is None:
            return {
                "prediction": None,
                "confidence": 0.0,
                "probabilities": {},
                "description": spec.description,
                "validation_accuracy": spec.validation_accuracy,
                "error": "Model is not loaded.",
            }

        try:
            prepared_image = self._prepare_image(image_path, spec)
            prediction_scores = model.predict(prepared_image, verbose=0)[0]
            winner_index = int(np.argmax(prediction_scores))

            return {
                "prediction": self.class_labels[winner_index],
                "confidence": float(prediction_scores[winner_index]),
                "probabilities": {
                    label: float(score)
                    for label, score in zip(self.class_labels, prediction_scores)
                },
                "description": spec.description,
                "validation_accuracy": spec.validation_accuracy,
                "error": None,
            }
        except Exception as exc:
            logger.exception("Prediction failed for %s", model_name)
            return {
                "prediction": None,
                "confidence": 0.0,
                "probabilities": {},
                "description": spec.description,
                "validation_accuracy": spec.validation_accuracy,
                "error": str(exc),
            }

    def predict_all(self, image_path: Path) -> dict[str, Any]:
        predictions = {
            model_name: self.predict_model(image_path, model_name)
            for model_name in self.model_specs
        }
        return {
            "predictions": predictions,
            "consensus": self._build_consensus(predictions),
        }

    def _build_consensus(self, predictions: dict[str, dict[str, Any]]) -> dict[str, Any]:
        valid_predictions: list[dict[str, Any]] = []

        for model_name, result in predictions.items():
            if not result["prediction"] or not result["probabilities"]:
                continue
            valid_predictions.append(
                {
                    "name": model_name,
                    "prediction": result["prediction"],
                    "probabilities": result["probabilities"],
                    "weight": self.model_specs[model_name].validation_accuracy,
                }
            )

        if not valid_predictions:
            return {
                "prediction": "Unavailable",
                "confidence": 0.0,
                "method": "weighted_probability_voting",
                "voting_models": 0,
                "weights_used": {},
                "class_probabilities": {},
                "source_model": "none",
            }

        total_weight = sum(item["weight"] for item in valid_predictions) or float(len(valid_predictions))
        normalized_weights = {
            item["name"]: item["weight"] / total_weight if total_weight else 0.0
            for item in valid_predictions
        }

        class_scores = {label: 0.0 for label in self.class_labels}
        for item in valid_predictions:
            for label, probability in item["probabilities"].items():
                class_scores[label] += normalized_weights[item["name"]] * float(probability)

        prediction = max(class_scores, key=class_scores.get)
        source_model = max(
            valid_predictions,
            key=lambda item: normalized_weights[item["name"]] * item["probabilities"][prediction],
        )["name"]

        return {
            "prediction": prediction,
            "confidence": float(class_scores[prediction]),
            "method": "weighted_probability_voting",
            "voting_models": len(valid_predictions),
            "weights_used": {
                name: float(weight)
                for name, weight in normalized_weights.items()
            },
            "class_probabilities": {
                label: float(score)
                for label, score in class_scores.items()
            },
            "source_model": source_model,
        }

    def get_model_info(self) -> dict[str, dict[str, Any]]:
        info: dict[str, dict[str, Any]] = {}
        for model_name, spec in self.model_specs.items():
            model = self.models[model_name]
            info[model_name] = {
                "filename": spec.filename,
                "description": spec.description,
                "input_size": list(spec.input_size),
                "validation_accuracy": spec.validation_accuracy,
                "loaded": model is not None,
            }

            if model is not None:
                try:
                    info[model_name]["parameters"] = int(model.count_params())
                except Exception:
                    info[model_name]["parameters"] = "unknown"
            else:
                info[model_name]["parameters"] = "not loaded"

        return info
