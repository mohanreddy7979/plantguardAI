from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from backend.app.config import settings
from backend.app.database.mongodb import init_db, get_db, is_mock_db
from backend.app.ml.model_manager import model_manager
from backend.app.api import auth, predict, diseases, weather, chatbot

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles startup and shutdown lifecycle events.
    Triggers DB connection, data seeding, and ML model preloading.
    """
    # Startup:
    # 1. Connect to Database (Atlas or local mock)
    await init_db()
    # 2. Load Deep Learning model weights
    model_manager.load_model()
    
    yield
    
    # Shutdown:
    # Cleanup connection pools (if needed)
    pass

# Initialize FastAPI App
app = FastAPI(
    title="AI Plant Disease Detection API",
    description=(
        "College Final-Year Project: An AI-powered Backend System combining "
        "Deep Learning (TensorFlow/Keras MobileNetV2), Computer Vision (OpenCV), "
        "FastAPI, and MongoDB for diagnosing crop diseases from images. "
        "Includes Grad-CAM visual heatmaps, weather warning risks, and crop care Q&A chatbot."
    ),
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS Middleware (for frontend integration)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve local static uploads (crucial for local fallback image access)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/health", tags=["System Health"])
async def health_check(db = Depends(get_db)):
    """
    Checks status of the FastAPI server, loaded model, and database.
    """
    db_status = "Mock In-Memory DB (Atlas Offline)" if is_mock_db else "Connected (MongoDB Atlas/Local)"
    model_status = "Loaded & Ready" if model_manager.is_loaded else "Deferred / File Missing"
    
    return {
        "status": "healthy",
        "database": db_status,
        "ml_model": model_status,
        "version": "1.0.0"
    }

# Register modular routes
app.include_router(auth.router, prefix="/api/v1")
app.include_router(predict.router, prefix="/api/v1")
app.include_router(diseases.router, prefix="/api/v1")
app.include_router(weather.router, prefix="/api/v1")
app.include_router(chatbot.router, prefix="/api/v1")

# Mount frontend single page application at root
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

