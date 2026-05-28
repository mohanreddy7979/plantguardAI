import os
import numpy as np
import tensorflow as tf
from backend.app.config import settings
from backend.app.ml.preprocessor import ImagePreprocessor
from backend.app.ml.gradcam import GradCAM

# Standard PlantVillage disease classes
CLASSES = [
    "Apple___Apple_scab",
    "Apple___Black_rot",
    "Apple___Cedar_apple_rust",
    "Apple___healthy",
    "Blueberry___healthy",
    "Cherry_(including_sour)___Powdery_mildew",
    "Cherry_(including_sour)___healthy",
    "Corn___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn___Common_rust",
    "Corn___Northern_Leaf_Blight",
    "Corn___healthy",
    "Grape___Black_rot",
    "Grape___Esca_Black_Measles",
    "Grape___Leaf_blight_Isariopsis_Leaf_Spot",
    "Grape___healthy",
    "Orange___Haunglongbing_(Citrus_greening)",
    "Peach___Bacterial_spot",
    "Peach___healthy",
    "Pepper__bell___Bacterial_spot",
    "Pepper__bell___healthy",
    "Potato___Early_blight",
    "Potato___Late_blight",
    "Potato___healthy",
    "Raspberry___healthy",
    "Rice___Brown_Spot",
    "Rice___Leaf_Blast",
    "Rice___Neck_Blast",
    "Rice___healthy",
    "Soybean___healthy",
    "Squash___Powdery_mildew",
    "Strawberry___Leaf_scorch",
    "Strawberry___healthy",
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite",
    "Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato___Tomato_mosaic_virus",
    "Tomato___healthy"
]


class ModelManager:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(ModelManager, cls).__new__(cls, *args, **kwargs)
            cls._instance._model = None
            cls._instance._gradcam = None
        return cls._instance

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def load_model(self) -> bool:
        """
        Loads the saved Keras H5 model from settings.MODEL_PATH.
        """
        if self._model is not None:
            return True

        model_path = settings.MODEL_PATH
        if not os.path.exists(model_path):
            # We don't fail immediately to allow the service to boot and return an error or build a mock model.
            print(f"Warning: Model file not found at {model_path}. Model loading deferred.")
            return False

        try:
            # Load model using tf.keras
            self._model = tf.keras.models.load_model(model_path)
            self._gradcam = GradCAM(self._model)
            print(f"Successfully loaded model from {model_path}")
            return True
        except Exception as e:
            print(f"Error loading model from {model_path}: {str(e)}")
            return False

    def predict(self, image_bytes: bytes, top_k: int = 3) -> dict:
        """
        Runs the image prediction pipeline: preprocessing, inference, severity extraction, 
        and Grad-CAM heatmap visualization overlay generation.
        """
        if self._model is None:
            loaded = self.load_model()
            if not loaded:
                raise RuntimeError(
                    f"Model is not loaded. Please generate a model file at '{settings.MODEL_PATH}'."
                )

        # Preprocess raw image bytes for CNN input shape
        img_array = ImagePreprocessor.preprocess_for_inference(image_bytes)

        # Perform forward pass prediction
        predictions_prob = self._model.predict(img_array)[0]

        # Get top-K predictions sorted descending
        top_k_indices = np.argsort(predictions_prob)[::-1][:top_k]

        top_predictions = []
        for idx in top_k_indices:
            label = CLASSES[idx]
            plant, disease_raw = label.split("___")
            disease_clean = disease_raw.replace("_", " ")
            
            top_predictions.append({
                "disease": "Healthy" if disease_clean.lower() == "healthy" else f"{plant} {disease_clean}",
                "confidence": float(predictions_prob[idx]) * 100
            })

        # Set primary prediction (highest probability)
        primary_idx = top_k_indices[0]
        primary_label = CLASSES[primary_idx]
        primary_plant, primary_disease_raw = primary_label.split("___")
        primary_disease = primary_disease_raw.replace("_", " ")
        primary_confidence = float(predictions_prob[primary_idx]) * 100

        is_healthy = "healthy" in primary_disease_raw.lower()

        # Severity Estimation: simple heuristic based on confidence scores & status
        if is_healthy:
            severity = "Healthy"
            disease_name = "Healthy"
        else:
            disease_name = f"{primary_plant} {primary_disease}"
            if primary_confidence > 85.0:
                severity = "Severe"
            elif primary_confidence > 60.0:
                severity = "Moderate"
            else:
                severity = "Mild"

        # Generate Grad-CAM activation heatmap overlay
        heatmap = self._gradcam.generate_heatmap(img_array, primary_idx)
        heatmap_overlay_bytes = self._gradcam.overlay_heatmap(image_bytes, heatmap)

        return {
            "success": True,
            "plant": primary_plant,
            "disease": disease_name,
            "confidence": round(primary_confidence, 2),
            "severity": severity,
            "top_predictions": [
                {
                    "disease": item["disease"],
                    "confidence": round(item["confidence"], 2)
                }
                for item in top_predictions
            ],
            "heatmap_bytes": heatmap_overlay_bytes
        }

# Global singleton instance
model_manager = ModelManager()
