import os
import uuid
import cloudinary
import cloudinary.uploader
from backend.app.config import settings

class CloudinaryService:
    def __init__(self):
        self.is_configured = False
        
        # Check if Cloudinary credentials are set
        if (settings.CLOUDINARY_CLOUD_NAME and 
            settings.CLOUDINARY_API_KEY and 
            settings.CLOUDINARY_API_SECRET):
            try:
                cloudinary.config(
                    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
                    api_key=settings.CLOUDINARY_API_KEY,
                    api_secret=settings.CLOUDINARY_API_SECRET,
                    secure=True
                )
                self.is_configured = True
                print("Cloudinary storage configured successfully.")
            except Exception as e:
                print(f"Error configuring Cloudinary: {str(e)}. Falling back to local storage.")
        else:
            print("Cloudinary credentials not provided. Falling back to local storage.")

    def upload_image(self, file_bytes: bytes, prefix: str = "plant") -> str:
        """
        Uploads image to Cloudinary if configured. 
        Otherwise, saves it locally in the static upload directory and returns a local URL.
        """
        unique_id = uuid.uuid4().hex
        filename = f"{prefix}_{unique_id}.jpg"
        
        if self.is_configured:
            try:
                # Upload directly to Cloudinary folder "plant_diseases"
                upload_result = cloudinary.uploader.upload(
                    file_bytes,
                    folder="plant_diseases",
                    public_id=filename.split(".")[0],
                    resource_type="image"
                )
                return upload_result.get("secure_url")
            except Exception as e:
                print(f"Cloudinary upload failed: {str(e)}. Attempting local save fallback...")

        # Local fallback save
        local_path = os.path.join(settings.UPLOAD_DIR, filename)
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        
        with open(local_path, "wb") as f:
            f.write(file_bytes)
            
        # Return URL pointing to local server's static directory path
        return f"/static/uploads/{filename}"

# Global storage service instance
storage_service = CloudinaryService()
