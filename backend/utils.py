#!/usr/bin/env python3
"""
Utility functions for the Blood Group Detection API
"""

import os
import mimetypes
from PIL import Image
import numpy as np
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

# Configuration constants
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff'}
ALLOWED_MIME_TYPES = {
    'image/jpeg', 'image/jpg', 'image/png', 
    'image/bmp', 'image/tiff'
}
MIN_IMAGE_SIZE = (50, 50)
MAX_IMAGE_SIZE = (2000, 2000)

def validate_image(file) -> Dict[str, Any]:
    """
    Comprehensive image validation
    
    Args:
        file: UploadFile object from FastAPI
        
    Returns:
        Dict with validation result and error message if any
    """
    try:
        # Check file size
        if hasattr(file, 'size') and file.size > MAX_FILE_SIZE:
            return {
                "valid": False,
                "error": f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
            }
        
        # Check file extension
        if file.filename:
            file_ext = os.path.splitext(file.filename)[1].lower()
            if file_ext not in ALLOWED_EXTENSIONS:
                return {
                    "valid": False,
                    "error": f"Invalid file extension. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
                }
        
        # Check MIME type
        mime_type, _ = mimetypes.guess_type(file.filename)
        if mime_type not in ALLOWED_MIME_TYPES:
            return {
                "valid": False,
                "error": f"Invalid file type. Allowed: {', '.join(ALLOWED_MIME_TYPES)}"
            }
        
        # Try to open and validate image
        try:
            # Reset file pointer
            file.file.seek(0)
            
            # Open image with PIL
            image = Image.open(file.file)
            
            # Check image dimensions
            width, height = image.size
            if width < MIN_IMAGE_SIZE[0] or height < MIN_IMAGE_SIZE[1]:
                return {
                    "valid": False,
                    "error": f"Image too small. Minimum size: {MIN_IMAGE_SIZE[0]}x{MIN_IMAGE_SIZE[1]}"
                }
            
            if width > MAX_IMAGE_SIZE[0] or height > MAX_IMAGE_SIZE[1]:
                return {
                    "valid": False,
                    "error": f"Image too large. Maximum size: {MAX_IMAGE_SIZE[0]}x{MAX_IMAGE_SIZE[1]}"
                }
            
            # Check if image has valid format
            if image.format not in ['JPEG', 'PNG', 'BMP', 'TIFF']:
                return {
                    "valid": False,
                    "error": "Invalid image format"
                }
            
            # Reset file pointer for later use
            file.file.seek(0)
            
            return {
                "valid": True,
                "image_info": {
                    "width": width,
                    "height": height,
                    "format": image.format,
                    "mode": image.mode
                }
            }
            
        except Exception as e:
            return {
                "valid": False,
                "error": f"Invalid image file: {str(e)}"
            }
            
    except Exception as e:
        return {
            "valid": False,
            "error": f"File validation error: {str(e)}"
        }

def create_response_format(predictions: Dict, metadata: Dict = None) -> Dict:
    """
    Create standardized response format
    
    Args:
        predictions: Dictionary of model predictions
        metadata: Additional metadata to include
        
    Returns:
        Formatted response dictionary
    """
    response = {
        "predictions": predictions,
        "metadata": metadata or {},
        "class_labels": ['A+', 'A-', 'AB+', 'AB-', 'B+', 'B-', 'O+', 'O-']
    }
    
    # Add consensus if multiple predictions
    if len(predictions) > 1:
        valid_predictions = [
            pred for pred in predictions.values() 
            if pred.get('prediction') and 'error' not in pred
        ]
        
        if valid_predictions:
            # Simple voting mechanism
            prediction_votes = {}
            confidence_sum = {}
            
            for pred in valid_predictions:
                blood_group = pred['prediction']
                confidence = pred['confidence']
                
                if blood_group in prediction_votes:
                    prediction_votes[blood_group] += 1
                    confidence_sum[blood_group] += confidence
                else:
                    prediction_votes[blood_group] = 1
                    confidence_sum[blood_group] = confidence
            
            # Find consensus
            consensus_prediction = max(prediction_votes.keys(), 
                                    key=lambda x: prediction_votes[x])
            consensus_confidence = confidence_sum[consensus_prediction] / prediction_votes[consensus_prediction]
            
            response["consensus"] = {
                "prediction": consensus_prediction,
                "confidence": consensus_confidence,
                "votes": prediction_votes[consensus_prediction],
                "total_models": len(valid_predictions)
            }
    
    return response

def preprocess_image_for_display(image_path: str, target_size: tuple = (256, 256)) -> Dict:
    """
    Preprocess image for display purposes
    
    Args:
        image_path: Path to the image file
        target_size: Target size for resizing
        
    Returns:
        Dictionary with processed image info
    """
    try:
        image = Image.open(image_path)
        
        # Convert to RGB if necessary
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Get original dimensions
        original_size = image.size
        
        # Resize image
        image_resized = image.resize(target_size, Image.Resampling.LANCZOS)
        
        # Convert to numpy array
        image_array = np.array(image_resized)
        
        return {
            "success": True,
            "original_size": original_size,
            "processed_size": target_size,
            "image_array": image_array,
            "image_shape": image_array.shape
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

def calculate_image_quality_score(image_path: str) -> Dict:
    """
    Calculate basic image quality metrics
    
    Args:
        image_path: Path to the image file
        
    Returns:
        Dictionary with quality metrics
    """
    try:
        image = Image.open(image_path)
        image_array = np.array(image.convert('L'))  # Convert to grayscale
        
        # Calculate basic quality metrics
        mean_intensity = np.mean(image_array)
        std_intensity = np.std(image_array)
        
        # Contrast measure (standard deviation)
        contrast_score = std_intensity / 255.0
        
        # Brightness measure
        brightness_score = mean_intensity / 255.0
        
        # Sharpness measure (using Laplacian variance)
        laplacian_var = np.var(np.array([
            [0, -1, 0],
            [-1, 4, -1],
            [0, -1, 0]
        ]))
        
        # Overall quality score (simple heuristic)
        quality_score = min(1.0, (contrast_score + (1 - abs(brightness_score - 0.5) * 2)) / 2)
        
        return {
            "success": True,
            "quality_score": quality_score,
            "contrast": contrast_score,
            "brightness": brightness_score,
            "mean_intensity": mean_intensity,
            "std_intensity": std_intensity,
            "recommendations": get_quality_recommendations(quality_score, contrast_score, brightness_score)
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

def get_quality_recommendations(quality_score: float, contrast: float, brightness: float) -> list:
    """
    Generate image quality recommendations
    
    Args:
        quality_score: Overall quality score (0-1)
        contrast: Contrast score (0-1)
        brightness: Brightness score (0-1)
        
    Returns:
        List of recommendations
    """
    recommendations = []
    
    if quality_score < 0.5:
        recommendations.append("Image quality is low. Consider using a higher resolution image.")
    
    if contrast < 0.3:
        recommendations.append("Low contrast detected. Ensure good lighting and clear fingerprint ridges.")
    
    if brightness < 0.3:
        recommendations.append("Image is too dark. Increase lighting or brightness.")
    elif brightness > 0.7:
        recommendations.append("Image is too bright. Reduce lighting or exposure.")
    
    if not recommendations:
        recommendations.append("Image quality is good for processing.")
    
    return recommendations

def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human readable format
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string
    """
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"

def log_prediction_request(request_id: str, filename: str, models_used: list, processing_time: float):
    """
    Log prediction request for analytics
    
    Args:
        request_id: Unique request identifier
        filename: Original filename
        models_used: List of models used for prediction
        processing_time: Time taken for processing
    """
    logger.info(f"PREDICTION_LOG: {request_id} | {filename} | {','.join(models_used)} | {processing_time:.2f}s")

def create_error_response(error_message: str, error_code: str = "GENERAL_ERROR") -> Dict:
    """
    Create standardized error response
    
    Args:
        error_message: Human readable error message
        error_code: Error code for programmatic handling
        
    Returns:
        Formatted error response
    """
    return {
        "error": True,
        "error_code": error_code,
        "message": error_message,
        "timestamp": np.datetime64('now').isoformat()
    }

# Configuration validation
def validate_model_config(config: Dict) -> bool:
    """
    Validate model configuration
    
    Args:
        config: Model configuration dictionary
        
    Returns:
        True if valid, False otherwise
    """
    required_keys = ['file', 'preprocess', 'input_size', 'description']
    
    for key in required_keys:
        if key not in config:
            logger.error(f"Missing required config key: {key}")
            return False
    
    return True