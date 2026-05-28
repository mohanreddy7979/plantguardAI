import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PORT: int = 8000
    HOST: str = "0.0.0.0"
    
    # Database
    MONGODB_URL: Optional[str] = None
    
    # Security
    JWT_SECRET_KEY: str = "9a15bdfc5d8fe88cbdfb75fcf958f2eb89bc298516da8dfbe8e03e5c94fa221b"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    # Cloudinary Cloud Storage
    CLOUDINARY_CLOUD_NAME: Optional[str] = None
    CLOUDINARY_API_KEY: Optional[str] = None
    CLOUDINARY_API_SECRET: Optional[str] = None
    
    # Machine Learning
    MODEL_PATH: str = "saved_models/plant_disease_model.h5"
    CONFIDENCE_THRESHOLD: float = 0.50
    
    # Weather API (OpenWeatherMap)
    OPENWEATHER_API_KEY: Optional[str] = None
    
    # Static Uploads directory for local fallback
    UPLOAD_DIR: str = "static/uploads"
    
    # Pydantic Settings Configuration
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8", 
        extra="ignore"
    )

# Instantiate settings
settings = Settings()

# Ensure local upload directories exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.dirname(settings.MODEL_PATH) or "saved_models", exist_ok=True)
