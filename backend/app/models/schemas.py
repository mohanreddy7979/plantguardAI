from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# --- Authentication Schemas ---

class UserSignUp(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, description="Unique username")
    email: EmailStr = Field(..., description="Valid email address")
    password: str = Field(..., min_length=6, description="Minimum 6 character password")

class UserLogin(BaseModel):
    email: EmailStr = Field(..., description="Registered email address")
    password: str = Field(..., description="Account password")

class UserResponse(BaseModel):
    id: str = Field(..., alias="_id", description="User ID in database")
    username: str
    email: EmailStr
    created_at: datetime
    
    class Config:
        populate_by_name = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, str]

# --- Disease Schemas ---

class DiseaseInfoResponse(BaseModel):
    class_name: str
    plant: str
    disease: str
    description: str
    symptoms: List[str]
    precautions: List[str]
    treatments: List[str]

# --- Prediction Schemas ---

class TopPrediction(BaseModel):
    disease: str
    confidence: float

class PredictionResponse(BaseModel):
    success: bool
    plant: str
    disease: str
    confidence: float
    severity: str
    symptoms: List[str]
    precautions: List[str]
    treatments: List[str]
    top_predictions: List[TopPrediction]
    
    # Advanced stats
    image_url: str
    heatmap_url: Optional[str] = None
    is_blurry: bool
    blur_variance: float
    timestamp: datetime

class PredictionHistoryResponse(BaseModel):
    id: str = Field(..., alias="_id")
    plant: str
    disease: str
    confidence: float
    severity: str
    image_url: str
    heatmap_url: Optional[str] = None
    timestamp: datetime

    class Config:
        populate_by_name = True

# --- Chatbot Schemas ---

class ChatbotRequest(BaseModel):
    question: str = Field(..., min_length=2, description="User question about plant care or diseases")

class ChatbotResponse(BaseModel):
    answer: str
    suggested_diseases: Optional[List[str]] = None

# --- Weather Schemas ---

class WeatherAdvisoryResponse(BaseModel):
    location: str
    temp_c: float
    humidity: int
    condition: str
    risk_level: str  # High, Medium, Low
    disease_warnings: List[str]
    advisory: str
