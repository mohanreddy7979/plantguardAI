import os
import pytest
import numpy as np
import tensorflow as tf
from backend.app.ml.preprocessor import ImagePreprocessor
from backend.app.ml.model_manager import model_manager, CLASSES

@pytest.fixture
def sample_image_bytes():
    """Generates a dummy 224x224 RGB image encoded in JPEG format."""
    # Create random image array
    img_array = np.random.randint(0, 256, (224, 224, 3), dtype=np.uint8)
    import cv2
    _, buffer = cv2.imencode(".jpg", img_array)
    return buffer.tobytes()

def test_image_validation(sample_image_bytes):
    # Test valid image bytes
    is_valid, msg = ImagePreprocessor.validate_image(sample_image_bytes)
    assert is_valid is True
    assert msg == "Success"
    
    # Test invalid image bytes
    is_valid, msg = ImagePreprocessor.validate_image(b"invalid_bytes_here")
    assert is_valid is False
    assert "Invalid or corrupted image" in msg

def test_blur_detection(sample_image_bytes):
    # Running blur detection
    is_blurry, variance = ImagePreprocessor.is_blurry(sample_image_bytes)
    assert isinstance(is_blurry, bool)
    assert isinstance(variance, float)

def test_preprocessing(sample_image_bytes):
    img_array = ImagePreprocessor.preprocess_for_inference(sample_image_bytes)
    assert img_array.shape == (1, 224, 224, 3)
    assert np.max(img_array) <= 1.0
    assert np.min(img_array) >= 0.0

def test_model_loading_and_prediction(sample_image_bytes):
    # Verify the model is located on disk (since we ran generator)
    assert os.path.exists("saved_models/plant_disease_model.h5")
    
    # Load model
    loaded = model_manager.load_model()
    assert loaded is True
    assert model_manager.is_loaded is True
    
    # Run prediction
    result = model_manager.predict(sample_image_bytes)
    assert result["success"] is True
    assert "plant" in result
    assert "disease" in result
    assert "confidence" in result
    assert "severity" in result
    assert len(result["top_predictions"]) == 3
    assert "heatmap_bytes" in result
    assert isinstance(result["heatmap_bytes"], bytes)
