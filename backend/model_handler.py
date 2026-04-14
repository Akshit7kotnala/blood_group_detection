#!/usr/bin/env python3
"""
Model Handler for Blood Group Detection
Handles loading, preprocessing, and inference for all 4 models
"""

import os
import json
import numpy as np
import tensorflow as tf
from pathlib import Path
import tempfile
import zipfile
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
from tensorflow.keras.applications.resnet50 import preprocess_input as resnet_preprocess
from tensorflow.keras.applications.vgg16 import preprocess_input as vgg_preprocess
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CompatDense(tf.keras.layers.Dense):
    """Ignore unknown serialization keys from models saved with newer Keras builds."""

    @classmethod
    def from_config(cls, config):
        config = dict(config)
        config.pop("quantization_config", None)
        return super().from_config(config)

class BloodGroupModelHandler:
    def __init__(self, models_dir=None):
        """
        Initialize the model handler with all 4 trained models
        """
        self.models_dir = self._resolve_models_dir(models_dir)
        self.models = {}
        self.class_labels = ['A+', 'A-', 'AB+', 'AB-', 'B+', 'B-', 'O+', 'O-']
        
        # Model configurations
        self.model_configs = {
            'resnet34': {
                'files': ['resnet34_model.h5'],
                'preprocess': resnet_preprocess,
                'input_size': (256, 256),
                'description': 'ResNet34 with Transfer Learning'
            },
            'vgg16': {
                'files': ['vgg16_model.h5', 'blood_group_detectionvgg16.h5'],
                'preprocess': vgg_preprocess,
                'input_size': (256, 256),
                'description': 'VGG16 with Transfer Learning'
            },
            'lenet': {
                'files': ['model_blood_group_detection_lenet.keras'],
                'preprocess': self._normalize_only,
                'input_size': (224, 224),
                'description': 'LeNet Architecture'
            },
            'alexnet': {
                'files': ['alexnet_model.h5', 'model_blood_group_detection_alextnet.keras'],
                'preprocess': self._normalize_only,
                'input_size': (256, 256),
                'description': 'AlexNet Architecture'
            }
        }
        
        self.load_all_models()

    def _resolve_models_dir(self, models_dir):
        """Resolve models/ for both the monorepo and standalone backend deployments."""
        if models_dir is not None:
            return Path(models_dir)

        current_dir = Path(__file__).resolve().parent
        candidate_dirs = [
            Path(os.getenv("MODELS_DIR")) if os.getenv("MODELS_DIR") else None,
            current_dir / "models",
            current_dir.parent / "models",
        ]

        for candidate in candidate_dirs:
            if candidate is not None and candidate.exists():
                return candidate

        # Default to a local models/ folder so the container path stays predictable.
        return current_dir / "models"
    
    def _normalize_only(self, x):
        """Simple normalization for LeNet and AlexNet"""
        return x / 255.0
    
    def _lenet_preprocess(self, x):
        """Special preprocessing for LeNet - convert to grayscale and normalize"""
        # Convert RGB to grayscale
        import tensorflow as tf
        if len(x.shape) == 4 and x.shape[-1] == 3:
            # Convert RGB to grayscale using standard weights
            x = tf.reduce_mean(x, axis=-1, keepdims=True)
        return x / 255.0
    
    def load_all_models(self):
        """Load all trained models"""
        logger.info("Loading all models...")
        
        for model_name, config in self.model_configs.items():
            model_path = self._resolve_model_path(config['files'])
            
            try:
                if model_path is not None:
                    self.models[model_name] = self._load_model_with_fallback(model_path)
                    logger.info(f"✅ Loaded {model_name} successfully from {model_path.name}")
                else:
                    expected_files = ", ".join(config['files'])
                    logger.warning(f"⚠️ Model file not found for {model_name}. Tried: {expected_files}")
                    self.models[model_name] = None
            except Exception as e:
                logger.error(f"❌ Error loading {model_name}: {str(e)}")
                self.models[model_name] = None
        
        logger.info(f"Loaded {len([m for m in self.models.values() if m is not None])}/4 models")

    def _resolve_model_path(self, candidate_files):
        """Find the first existing filename for a configured model."""
        for filename in candidate_files:
            model_path = self.models_dir / filename
            if model_path.exists():
                return model_path
        return None

    def _load_model_with_fallback(self, model_path):
        """Load models with compatibility fallbacks for older/newer Keras formats."""
        try:
            return load_model(str(model_path), compile=False)
        except Exception as exc:
            logger.warning(f"Primary load failed for {model_path.name}: {exc}")
            if model_path.suffix == ".keras":
                sanitized_model_path = self._create_sanitized_keras_archive(model_path)
                return load_model(
                    str(sanitized_model_path),
                    compile=False,
                    safe_mode=False,
                    custom_objects={"Dense": CompatDense}
                )
            return load_model(
                str(model_path),
                compile=False,
                safe_mode=False,
                custom_objects={"Dense": CompatDense}
            )

    def _create_sanitized_keras_archive(self, model_path):
        """Create a temporary .keras archive with unsupported config keys removed."""
        temp_file = tempfile.NamedTemporaryFile(suffix=".keras", delete=False)
        temp_file.close()

        with zipfile.ZipFile(model_path, "r") as src, zipfile.ZipFile(temp_file.name, "w") as dst:
            for member in src.infolist():
                data = src.read(member.filename)
                if member.filename == "config.json":
                    config = json.loads(data)
                    self._strip_unsupported_keys(config)
                    data = json.dumps(config).encode("utf-8")
                dst.writestr(member, data)

        return Path(temp_file.name)

    def _strip_unsupported_keys(self, obj):
        """Remove keys that break deserialization in the installed Keras version."""
        if isinstance(obj, dict):
            obj.pop("quantization_config", None)
            for value in obj.values():
                self._strip_unsupported_keys(value)
        elif isinstance(obj, list):
            for item in obj:
                self._strip_unsupported_keys(item)
    
    def preprocess_image(self, img_path, model_name):
        """
        Preprocess image for specific model
        """
        config = self.model_configs[model_name]
        
        # Load image
        img = image.load_img(img_path, target_size=config['input_size'])
        img_array = image.img_to_array(img)
        img_array = np.expand_dims(img_array, axis=0)
        
        # Apply model-specific preprocessing
        preprocessed = config['preprocess'](img_array)
        
        return preprocessed
    
    def predict_single_model(self, img_path, model_name):
        """
        Make prediction using a single model
        """
        if self.models[model_name] is None:
            return {
                'error': f'Model {model_name} not loaded',
                'prediction': None,
                'confidence': 0.0,
                'probabilities': {}
            }
        
        try:
            # Preprocess image
            preprocessed_img = self.preprocess_image(img_path, model_name)
            
            # Make prediction
            predictions = self.models[model_name].predict(preprocessed_img, verbose=0)
            predicted_class_idx = np.argmax(predictions[0])
            confidence = float(predictions[0][predicted_class_idx])
            
            # Create probability dictionary
            probabilities = {
                self.class_labels[i]: float(predictions[0][i]) 
                for i in range(len(self.class_labels))
            }
            
            return {
                'model_name': model_name,
                'prediction': self.class_labels[predicted_class_idx],
                'confidence': confidence,
                'probabilities': probabilities,
                'description': self.model_configs[model_name]['description']
            }
            
        except Exception as e:
            logger.error(f"Error in prediction for {model_name}: {str(e)}")
            return {
                'error': f'Prediction error: {str(e)}',
                'prediction': None,
                'confidence': 0.0,
                'probabilities': {}
            }
    
    def predict_all_models(self, img_path):
        """
        Make predictions using all loaded models
        """
        results = {}
        
        for model_name in self.model_configs.keys():
            results[model_name] = self.predict_single_model(img_path, model_name)
        
        # Use ResNet34 as the final prediction when it is available.
        valid_predictions = [
            result for result in results.values() 
            if result.get('prediction') is not None
        ]
        
        resnet_prediction = results.get('resnet34', {})

        if resnet_prediction.get('prediction') is not None:
            consensus = resnet_prediction['prediction']
            consensus_confidence = resnet_prediction['confidence']
            consensus_source = 'resnet34'
        elif valid_predictions:
            fallback_prediction = max(valid_predictions, key=lambda pred: pred['confidence'])
            consensus = fallback_prediction['prediction']
            consensus_confidence = fallback_prediction['confidence']
            consensus_source = fallback_prediction.get('model_name', 'fallback')
        else:
            consensus = "Unable to determine"
            consensus_confidence = 0.0
            consensus_source = 'none'
        
        results['consensus'] = {
            'prediction': consensus,
            'confidence': float(consensus_confidence),
            'voting_models': len(valid_predictions),
            'source_model': consensus_source
        }
        
        return results
    
    def get_model_info(self):
        """Get information about all models"""
        info = {}
        for model_name, config in self.model_configs.items():
            model_loaded = self.models[model_name] is not None
            info[model_name] = {
                'description': config['description'],
                'loaded': model_loaded,
                'input_size': config['input_size']
            }
            
            if model_loaded:
                try:
                    info[model_name]['parameters'] = str(self.models[model_name].count_params())
                except:
                    info[model_name]['parameters'] = 'Unknown'
            else:
                info[model_name]['parameters'] = 'Not loaded'
        
        return info

# Example usage and testing
if __name__ == "__main__":
    # Initialize handler
    handler = BloodGroupModelHandler()
    
    # Test with a sample image (update path as needed)
    test_image = "test_images/sample_fingerprint.jpg"
    
    if os.path.exists(test_image):
        results = handler.predict_all_models(test_image)
        
        print("🔮 Prediction Results:")
        print("=" * 50)
        
        for model_name, result in results.items():
            if model_name != 'consensus':
                if 'error' in result:
                    print(f"{model_name}: {result['error']}")
                else:
                    print(f"{model_name}: {result['prediction']} ({result['confidence']:.3f})")
        
        print(f"\n🏆 Consensus: {results['consensus']['prediction']} "
              f"({results['consensus']['confidence']:.3f})")
    else:
        print("Test image not found. Please add a test image to run predictions.")
