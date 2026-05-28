import io
import cv2
import numpy as np
from PIL import Image

class ImagePreprocessor:
    @staticmethod
    def validate_image(image_bytes: bytes, max_size_mb: float = 5.0) -> tuple[bool, str]:
        """
        Validates the image file size and verifies if it is a valid image format.
        """
        # Check size
        size_mb = len(image_bytes) / (1024 * 1024)
        if size_mb > max_size_mb:
            return False, f"File size ({size_mb:.2f} MB) exceeds maximum allowed size of {max_size_mb} MB"
        
        # Verify Image integrity using PIL
        try:
            img = Image.open(io.BytesIO(image_bytes))
            img.verify()
            
            # Reopen to check format because verify() closes the stream
            img = Image.open(io.BytesIO(image_bytes))
            if img.format.lower() not in ["jpeg", "jpg", "png"]:
                return False, f"Unsupported image format: {img.format}. Please upload JPEG or PNG."
        except Exception as e:
            return False, f"Invalid or corrupted image file: {str(e)}"
            
        return True, "Success"

    @staticmethod
    def is_blurry(image_bytes: bytes, threshold: float = 100.0) -> tuple[bool, float]:
        """
        Computes the Laplacian variance of the image to detect if it is blurry.
        Higher variance means more details (sharper). Below threshold means blurry.
        """
        try:
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                return True, 0.0
            
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            variance = cv2.Laplacian(gray, cv2.CV_64F).var()
            return bool(variance < threshold), float(variance)
        except Exception:
            # Fallback in case of CV processing issues
            return False, 0.0

    @staticmethod
    def preprocess_for_inference(image_bytes: bytes, target_size: tuple[int, int] = (224, 224)) -> np.ndarray:
        """
        Loads an image from raw bytes, resizes it to target size, normalizes pixels, 
        and expands the batch dimension for TensorFlow/Keras prediction.
        """
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img = img.resize(target_size)
        img_array = np.array(img, dtype=np.float32)
        
        # Standard normalization [0, 1]
        img_array = img_array / 255.0
        
        # Expand dimension to match (1, target_height, target_width, 3)
        img_array = np.expand_dims(img_array, axis=0)
        return img_array
